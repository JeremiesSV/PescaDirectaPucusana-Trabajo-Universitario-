from datetime import date, datetime
from uuid import UUID

from sqlalchemy import Select, func, select, update
from sqlalchemy.orm import Session

from app.domain.entities.desembarque import Especie
from app.domain.entities.gestion import Pagina
from app.domain.entities.lotes import (
    Captura,
    EstadoLote,
    Inventario,
    LotePesca,
    MovimientoInventario,
    OfertaCatalogo,
    TipoMovimiento,
)
from app.infrastructure.database.modelos import EmbarcacionORM as E
from app.infrastructure.database.modelos import EspecieORM as S
from app.infrastructure.database.modelos import InventarioORM as I
from app.infrastructure.database.modelos import LoteORM as L
from app.infrastructure.database.modelos import MovimientoInventarioORM as M
from app.infrastructure.database.modelos import RestriccionEspecieORM as R
from app.infrastructure.database.modelos import TurnoORM as T
from app.infrastructure.events.outbox import PublicadorOutbox


def _restriccion(fecha: date) -> Select:
    return select(R.id).where(
        R.especie_id == S.id, R.fecha_inicio <= fecha, R.fecha_fin >= fecha
    )


class LotesSQL:
    def __init__(self, bd: Session) -> None:
        self.bd = bd
        self.outbox = PublicadorOutbox(bd)

    def insertar(self, lote: LotePesca, inventario: Inventario) -> None:
        self.bd.add(
            L(
                id=lote.id,
                desembarque_id=lote.desembarque_id,
                especie_id=lote.especie_id,
                pescador_id=lote.pescador_id,
                peso_inicial_kg=lote.peso_inicial_kg,
                precio_kg=lote.precio_kg,
                estado=lote.estado.value,
                fecha_registro=lote.fecha_registro,
            )
        )
        self.bd.flush()
        self.bd.add(
            I(
                id=inventario.id,
                lote_id=lote.id,
                cantidad_fisica=inventario.cantidad_fisica,
                cantidad_comprometida=inventario.cantidad_comprometida,
            )
        )
        self.bd.flush()

    @staticmethod
    def _consulta() -> Select:
        return (
            select(L, I, S.nombre, E.id, E.nombre, E.matricula, T.fecha_fin)
            .join(I, I.lote_id == L.id)
            .join(S, S.id == L.especie_id)
            .join(T, T.id == L.desembarque_id)
            .join(E, E.id == T.embarcacion_id)
        )

    @staticmethod
    def _captura(
        fila: L,
        inventario: I,
        especie: str,
        barco: UUID,
        nombre: str,
        matricula: str,
        fecha_fin: datetime | None,
    ) -> Captura:
        return Captura(
            LotePesca(
                fila.id,
                fila.desembarque_id,
                fila.especie_id,
                fila.pescador_id,
                fila.peso_inicial_kg,
                fila.precio_kg,
                EstadoLote(fila.estado),
                fila.fecha_registro,
            ),
            Inventario(
                inventario.id,
                inventario.lote_id,
                inventario.cantidad_fisica,
                inventario.cantidad_comprometida,
            ),
            especie,
            barco,
            nombre,
            matricula,
            fecha_fin,
        )

    def obtener(
        self, id: UUID, propietario: UUID | None, *, bloquear: bool = False
    ) -> Captura | None:
        consulta = self._consulta().where(L.id == id)
        if propietario is not None:
            consulta = consulta.where(L.pescador_id == propietario)
        if bloquear:
            consulta = consulta.with_for_update(of=(L, I))
        fila = self.bd.execute(consulta).one_or_none()
        return self._captura(*fila) if fila else None

    def guardar(self, lote: LotePesca, inventario: Inventario) -> None:
        self.bd.execute(
            update(L).where(L.id == lote.id).values(estado=lote.estado.value)
        )
        self.bd.execute(
            update(I)
            .where(I.id == inventario.id)
            .values(
                cantidad_fisica=inventario.cantidad_fisica,
                cantidad_comprometida=inventario.cantidad_comprometida,
            )
        )

    def _pagina(self, consulta: Select, pagina: int, tamano: int) -> tuple[list, int]:
        total = (
            self.bd.scalar(
                select(func.count()).select_from(consulta.order_by(None).subquery())
            )
            or 0
        )
        filas = list(
            self.bd.execute(consulta.offset((pagina - 1) * tamano).limit(tamano))
        )
        return filas, total

    def listar(
        self,
        propietario: UUID | None,
        embarcacion: UUID | None,
        pagina: int,
        tamano: int,
    ) -> Pagina[Captura]:
        consulta = self._consulta().order_by(L.fecha_registro.desc(), L.id)
        if propietario is not None:
            consulta = consulta.where(L.pescador_id == propietario)
        if embarcacion is not None:
            consulta = consulta.where(E.id == embarcacion)
        filas, total = self._pagina(consulta, pagina, tamano)
        return Pagina([self._captura(*fila) for fila in filas], total, pagina, tamano)

    def ofertas(self, fecha: date) -> list[OfertaCatalogo]:
        disponible = I.cantidad_fisica - I.cantidad_comprometida
        consulta = (
            select(
                L.id,
                S.nombre,
                E.nombre,
                L.precio_kg,
                disponible,
                T.fecha_fin,
                L.pescador_id,
            )
            .join(I, I.lote_id == L.id)
            .join(S, S.id == L.especie_id)
            .join(T, T.id == L.desembarque_id)
            .join(E, E.id == T.embarcacion_id)
            .where(
                L.estado == EstadoLote.PUBLICADO,
                disponible > 0,
                S.activa.is_(True),
                ~_restriccion(fecha).exists(),
            )
        )
        return [OfertaCatalogo(*fila) for fila in self.bd.execute(consulta)]

    def especies_publicables(
        self, fecha: date, pagina: int, tamano: int
    ) -> Pagina[Especie]:
        filas, total = self._pagina(
            select(S)
            .where(S.activa.is_(True), ~_restriccion(fecha).exists())
            .order_by(S.nombre, S.id),
            pagina,
            tamano,
        )
        return Pagina(
            [Especie(s.id, s.nombre, s.categoria, s.activa) for (s,) in filas],
            total,
            pagina,
            tamano,
        )

    def movimiento(self, movimiento: MovimientoInventario) -> None:
        self.bd.add(
            M(
                id=movimiento.id,
                inventario_id=movimiento.inventario_id,
                tipo=movimiento.tipo.value,
                cantidad=movimiento.cantidad,
                fecha=movimiento.fecha,
                pedido_id=movimiento.pedido_id,
            )
        )

    def movimientos(
        self, inventario_id: UUID, pagina: int, tamano: int
    ) -> Pagina[MovimientoInventario]:
        consulta = (
            select(M)
            .where(M.inventario_id == inventario_id)
            .order_by(M.fecha.desc(), M.id)
        )
        filas, total = self._pagina(consulta, pagina, tamano)
        return Pagina(
            [
                MovimientoInventario(
                    m.id,
                    m.inventario_id,
                    TipoMovimiento(m.tipo),
                    m.cantidad,
                    m.fecha,
                    m.pedido_id,
                )
                for (m,) in filas
            ],
            total,
            pagina,
            tamano,
        )

    def registrar_evento(self, id: UUID, contenido: dict[str, object]) -> None:
        self.outbox.registrar(id, contenido)
