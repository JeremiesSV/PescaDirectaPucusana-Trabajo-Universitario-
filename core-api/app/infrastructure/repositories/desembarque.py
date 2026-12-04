from datetime import date
from uuid import UUID

from sqlalchemy import Select, func, or_, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased

from app.domain.entities.desembarque import (
    Especie,
    RestriccionEspecie,
    TurnoDesembarque,
)
from app.domain.entities.gestion import Pagina
from app.domain.errores import EspecieDuplicada, TurnoActivo
from app.domain.patterns.estado_turno import EstadoTurno
from app.infrastructure.database.modelos import EmbarcacionORM as E
from app.infrastructure.database.modelos import EspecieORM as S
from app.infrastructure.database.modelos import RestriccionEspecieORM as R
from app.infrastructure.database.modelos import TurnoORM as T


def _pagina(
    bd: Session, consulta: Select, pagina: int, tamano: int
) -> tuple[list, int]:
    total = (
        bd.scalar(select(func.count()).select_from(consulta.order_by(None).subquery()))
        or 0
    )
    return list(bd.execute(consulta.offset((pagina - 1) * tamano).limit(tamano))), total


class TurnosSQL:
    def __init__(self, bd: Session) -> None:
        self.bd = bd

    def bloquear_cola(self) -> None:
        # Bloqueo por transacción compartido por todas las instancias de core-api.
        self.bd.execute(text("SELECT pg_advisory_xact_lock(73503001)"))

    def siguiente_orden(self) -> int:
        ultimo = self.bd.scalar(select(T.orden).order_by(T.orden.desc()).limit(1))
        return (ultimo or 0) + 1

    def pendientes(self) -> list[UUID]:
        return list(
            self.bd.scalars(
                select(T.id).where(T.estado == EstadoTurno.EN_ESPERA).order_by(T.orden)
            )
        )

    def _consulta(self) -> Select:
        anterior = aliased(T)
        posicion = (
            select(func.count())
            .where(
                anterior.estado == EstadoTurno.EN_ESPERA,
                anterior.orden <= T.orden,
            )
            .correlate(T)
            .scalar_subquery()
        )
        return select(T, E.nombre, E.matricula, posicion).join(
            E, E.id == T.embarcacion_id
        )

    @staticmethod
    def _convertir(
        fila: T, nombre: str, matricula: str, posicion: int
    ) -> TurnoDesembarque:
        estado = EstadoTurno(fila.estado)
        return TurnoDesembarque(
            fila.id,
            fila.embarcacion_id,
            nombre,
            matricula,
            fila.orden,
            estado,
            fila.fecha_solicitud,
            fila.fecha_inicio,
            fila.fecha_fin,
            posicion if estado == EstadoTurno.EN_ESPERA else None,
        )

    def obtener(self, id: UUID) -> TurnoDesembarque | None:
        fila = self.bd.execute(self._consulta().where(T.id == id)).one_or_none()
        return self._convertir(*fila) if fila else None

    def guardar(self, turno: TurnoDesembarque, nuevo: bool) -> None:
        if nuevo:
            self.bd.add(
                T(
                    id=turno.id,
                    embarcacion_id=turno.embarcacion_id,
                    orden=turno.orden,
                    estado=turno.estado.value,
                    fecha_solicitud=turno.fecha_solicitud,
                )
            )
            try:
                self.bd.flush()
            except IntegrityError as error:
                if (
                    getattr(error.orig.diag, "constraint_name", None)
                    == "uq_turnos_embarcacion_activa"
                ):
                    raise TurnoActivo from error
                raise
        else:
            self.bd.execute(
                update(T)
                .where(T.id == turno.id)
                .values(
                    estado=turno.estado.value,
                    fecha_inicio=turno.fecha_inicio,
                    fecha_fin=turno.fecha_fin,
                )
            )

    def listar(
        self, propietario: UUID | None, vista: str, pagina: int, tamano: int
    ) -> Pagina[TurnoDesembarque]:
        consulta = self._consulta()
        if propietario is not None:
            consulta = consulta.where(E.pescador_id == propietario)
        if vista == "cola":
            consulta = consulta.where(T.estado == EstadoTurno.EN_ESPERA)
        elif vista == "completados":
            consulta = consulta.where(
                T.estado.in_(
                    [EstadoTurno.DESEMBARQUE_FINALIZADO, EstadoTurno.DESPACHADA]
                )
            )
        elif vista == "activos":
            consulta = consulta.where(
                T.estado.not_in([EstadoTurno.EN_ESPERA, EstadoTurno.DESPACHADA])
            )
        else:
            consulta = consulta.where(T.estado == EstadoTurno.DESPACHADA)
        filas, total = _pagina(
            self.bd,
            consulta.order_by(T.orden.desc() if vista == "historial" else T.orden),
            pagina,
            tamano,
        )
        return Pagina([self._convertir(*fila) for fila in filas], total, pagina, tamano)


class EspeciesSQL:
    def __init__(self, bd: Session) -> None:
        self.bd = bd

    @staticmethod
    def _especie(fila: S) -> Especie:
        return Especie(fila.id, fila.nombre, fila.categoria, fila.activa)

    @staticmethod
    def _restriccion(fila: R, fecha: date) -> RestriccionEspecie:
        return RestriccionEspecie(
            fila.id,
            fila.especie_id,
            fila.fecha_inicio,
            fila.fecha_fin,
            fila.motivo,
            fila.fecha_inicio <= fecha <= fila.fecha_fin,
        )

    def obtener(self, id: UUID, *, bloquear: bool = False) -> Especie | None:
        fila = self.bd.get(S, id, with_for_update=bloquear)
        return self._especie(fila) if fila else None

    def guardar(self, especie: Especie, nueva: bool) -> None:
        valores = {
            "nombre": especie.nombre,
            "categoria": especie.categoria,
            "activa": especie.activa,
        }
        try:
            if nueva:
                self.bd.add(S(id=especie.id, **valores))
                self.bd.flush()
            else:
                self.bd.execute(update(S).where(S.id == especie.id).values(**valores))
        except IntegrityError as error:
            if (
                getattr(error.orig.diag, "constraint_name", None)
                == "uq_especies_nombre_ci"
            ):
                raise EspecieDuplicada from error
            raise

    def listar(
        self, busqueda: str, activa: bool | None, pagina: int, tamano: int
    ) -> Pagina[Especie]:
        consulta = select(S)
        if busqueda:
            consulta = consulta.where(
                or_(
                    S.nombre.icontains(busqueda, autoescape=True),
                    S.categoria.icontains(busqueda, autoescape=True),
                )
            )
        if activa is not None:
            consulta = consulta.where(S.activa == activa)
        filas, total = _pagina(
            self.bd, consulta.order_by(S.nombre, S.id), pagina, tamano
        )
        return Pagina([self._especie(fila) for (fila,) in filas], total, pagina, tamano)

    def restriccion(
        self, id: UUID, especie: UUID, fecha: date
    ) -> RestriccionEspecie | None:
        fila = self.bd.scalar(select(R).where(R.id == id, R.especie_id == especie))
        return self._restriccion(fila, fecha) if fila else None

    def guardar_restriccion(self, restriccion: RestriccionEspecie, nueva: bool) -> None:
        datos = {
            "fecha_inicio": restriccion.fecha_inicio,
            "fecha_fin": restriccion.fecha_fin,
            "motivo": restriccion.motivo,
        }
        if nueva:
            self.bd.add(
                R(id=restriccion.id, especie_id=restriccion.especie_id, **datos)
            )
        else:
            self.bd.execute(update(R).where(R.id == restriccion.id).values(**datos))

    def listar_restricciones(
        self, id: UUID, fecha: date, vigente: bool | None, pagina: int, tamano: int
    ) -> Pagina[RestriccionEspecie]:
        consulta = select(R).where(R.especie_id == id)
        if vigente is True:
            consulta = consulta.where(R.fecha_inicio <= fecha, R.fecha_fin >= fecha)
        elif vigente is False:
            consulta = consulta.where(or_(R.fecha_inicio > fecha, R.fecha_fin < fecha))
        filas, total = _pagina(
            self.bd, consulta.order_by(R.fecha_inicio.desc(), R.id), pagina, tamano
        )
        return Pagina(
            [self._restriccion(fila, fecha) for (fila,) in filas], total, pagina, tamano
        )

    def tiene_restriccion(self, id: UUID, fecha: date) -> bool:
        consulta = select(R.id).where(
            R.especie_id == id, R.fecha_inicio <= fecha, R.fecha_fin >= fecha
        )
        return bool(self.bd.scalar(select(consulta.exists())))
