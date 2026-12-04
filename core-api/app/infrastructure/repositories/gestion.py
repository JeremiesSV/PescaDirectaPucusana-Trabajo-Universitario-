from uuid import UUID

from sqlalchemy import func, or_, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.entities.gestion import Embarcacion, Pagina, RegistroAuditoria
from app.domain.errores import MatriculaDuplicada
from app.infrastructure.database.modelos import EmbarcacionORM, RegistroAuditoriaORM

_ESTADOS = {
    "EN_ESPERA": "En espera",
    "ATRACADA": "Atracada",
    "DESEMBARCANDO": "Desembarcando",
    "DESEMBARQUE_FINALIZADO": "Desembarque finalizado",
    "DESPACHADA": "Despachada",
}


class EmbarcacionesSQL:
    def __init__(self, bd: Session) -> None:
        self.bd = bd

    def guardar(self, embarcacion: Embarcacion, *, nueva: bool) -> None:
        valores = {"nombre": embarcacion.nombre, "matricula": embarcacion.matricula}
        if nueva:
            consulta = insert(EmbarcacionORM).values(
                id=embarcacion.id, pescador_id=embarcacion.pescador_id, **valores
            )
        else:
            consulta = (
                update(EmbarcacionORM)
                .where(EmbarcacionORM.id == embarcacion.id)
                .values(**valores)
            )
        try:
            self.bd.execute(consulta)
        except IntegrityError as error:
            if (
                getattr(error.orig.diag, "constraint_name", None)
                == "uq_embarcaciones_matricula"
            ):
                raise MatriculaDuplicada from error
            raise

    def por_id(
        self, id: UUID, propietario: UUID | None, *, bloquear: bool = False
    ) -> Embarcacion | None:
        consulta = select(EmbarcacionORM).where(EmbarcacionORM.id == id)
        if propietario is not None:
            consulta = consulta.where(EmbarcacionORM.pescador_id == propietario)
        if bloquear:
            consulta = consulta.with_for_update()
        fila = self.bd.scalar(consulta)
        return self._convertir([fila])[0] if fila is not None else None

    def listar(
        self, propietario: UUID | None, busqueda: str, pagina: int, tamano: int
    ) -> Pagina[Embarcacion]:
        consulta = select(EmbarcacionORM)
        if propietario is not None:
            consulta = consulta.where(EmbarcacionORM.pescador_id == propietario)
        if busqueda:
            consulta = consulta.where(
                or_(
                    EmbarcacionORM.nombre.icontains(busqueda, autoescape=True),
                    EmbarcacionORM.matricula.icontains(busqueda, autoescape=True),
                )
            )
        total = (
            self.bd.scalar(select(func.count()).select_from(consulta.subquery())) or 0
        )
        filas = list(
            self.bd.scalars(
                consulta.order_by(EmbarcacionORM.nombre, EmbarcacionORM.id)
                .offset((pagina - 1) * tamano)
                .limit(tamano)
            )
        )
        return Pagina(self._convertir(filas), total, pagina, tamano)

    def _convertir(self, filas: list[EmbarcacionORM]) -> list[Embarcacion]:
        estados = {}
        # La tabla de ciclos se incorpora en la Etapa 3.
        if (
            filas
            and self.bd.scalar(text("SELECT to_regclass('turnos_desembarque')"))
            is not None
        ):
            estados = dict(
                self.bd.execute(
                    text(
                        "SELECT DISTINCT ON (embarcacion_id) embarcacion_id, estado "
                        "FROM turnos_desembarque WHERE embarcacion_id = ANY(:ids) "
                        "ORDER BY embarcacion_id, fecha_solicitud DESC, id DESC"
                    ),
                    {"ids": [fila.id for fila in filas]},
                )
                .tuples()
                .all()
            )
        return [
            Embarcacion(
                fila.id,
                fila.pescador_id,
                fila.nombre,
                fila.matricula,
                _ESTADOS.get(estados.get(fila.id, ""), "Registrada"),
            )
            for fila in filas
        ]


class AuditoriaSQL:
    def __init__(self, bd: Session) -> None:
        self.bd = bd

    def insertar(self, registro: RegistroAuditoria) -> None:
        self.bd.add(
            RegistroAuditoriaORM(
                id=registro.id,
                usuario_id=registro.usuario_id,
                accion=registro.accion,
                tipo_entidad=registro.tipo_entidad,
                entidad_id=registro.entidad_id,
                descripcion=registro.descripcion,
                fecha=registro.fecha,
            )
        )

    def listar(self, pagina: int, tamano: int) -> Pagina[RegistroAuditoria]:
        modelo = RegistroAuditoriaORM
        total = self.bd.scalar(select(func.count()).select_from(modelo)) or 0
        filas = self.bd.scalars(
            select(modelo)
            .order_by(modelo.fecha.desc(), modelo.id.desc())
            .offset((pagina - 1) * tamano)
            .limit(tamano)
        )
        return Pagina(
            [
                RegistroAuditoria(
                    f.id,
                    f.usuario_id,
                    f.accion,
                    f.tipo_entidad,
                    f.entidad_id,
                    f.descripcion,
                    f.fecha,
                )
                for f in filas
            ],
            total,
            pagina,
            tamano,
        )
