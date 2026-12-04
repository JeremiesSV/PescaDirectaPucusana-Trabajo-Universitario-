from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.domain.entities.gestion import Pagina
from app.domain.entities.pedidos import (
    BorradorPedido,
    DetallePedido,
    EstadoPedido,
    HistorialPedido,
    Pedido,
    SeleccionPedido,
)
from app.domain.interfaces.pedidos import Instantanea
from app.infrastructure.database.modelos import CambioBorradorORM as C
from app.infrastructure.database.modelos import DestinoORM as D
from app.infrastructure.database.modelos import DetallePedidoORM as X
from app.infrastructure.database.modelos import EspecieORM as E
from app.infrastructure.database.modelos import HistorialPedidoORM as H
from app.infrastructure.database.modelos import LoteORM as L
from app.infrastructure.database.modelos import PedidoORM as P


def _pedido(p: P) -> Pedido:
    return Pedido(
        p.id,
        p.comprador_id,
        p.pescador_id,
        p.destino_id,
        EstadoPedido(p.estado),
        p.fecha_creacion,
        p.costo_flete,
    )


class PedidosSQL:
    def __init__(self, bd: Session) -> None:
        self.bd = bd

    def insertar(self, pedido: Pedido) -> None:
        self.bd.add(
            P(
                id=pedido.id,
                comprador_id=pedido.comprador_id,
                estado=pedido.estado.value,
                fecha_creacion=pedido.fecha_creacion,
            )
        )
        self.bd.flush()

    def guardar(self, pedido: Pedido) -> None:
        self.bd.execute(
            update(P)
            .where(P.id == pedido.id)
            .values(
                pescador_id=pedido.pescador_id,
                destino_id=pedido.destino_id,
                estado=pedido.estado.value,
                costo_flete=pedido.costo_flete,
            )
        )

    def obtener(self, id: UUID, *, bloquear: bool = False) -> Pedido | None:
        fila = self.bd.get(P, id, with_for_update=bloquear)
        return _pedido(fila) if fila is not None else None

    def listar(
        self,
        comprador: UUID | None,
        pescador: UUID | None,
        estado: EstadoPedido | None,
        pagina: int,
        tamano: int,
    ) -> Pagina[Pedido]:
        consulta = select(P)
        if comprador is not None:
            consulta = consulta.where(P.comprador_id == comprador)
        if pescador is not None:
            consulta = consulta.where(
                P.pescador_id == pescador, P.estado != EstadoPedido.BORRADOR
            )
        if estado is not None:
            consulta = consulta.where(P.estado == estado)
        total = (
            self.bd.scalar(select(func.count()).select_from(consulta.subquery())) or 0
        )
        filas = self.bd.scalars(
            consulta.order_by(P.fecha_creacion.desc(), P.id)
            .offset((pagina - 1) * tamano)
            .limit(tamano)
        )
        return Pagina([_pedido(f) for f in filas], total, pagina, tamano)

    def eliminar_borrador(self, id: UUID) -> None:
        self.bd.execute(delete(C).where(C.pedido_id == id))
        self.bd.execute(delete(P).where(P.id == id))

    def guardar_cambio(
        self, id: UUID, orden: int, borrador: BorradorPedido, fecha: datetime
    ) -> None:
        self.bd.add(
            C(
                id=uuid4(),
                pedido_id=id,
                orden=orden,
                contenido=borrador.contenido(),
                fecha=fecha,
            )
        )
        self.bd.flush()

    def cambios(self, id: UUID) -> list[Instantanea]:
        # Solo se requieren la cima y su predecesor. El índice mantiene la búsqueda acotada.
        filas = self.bd.scalars(
            select(C).where(C.pedido_id == id).order_by(C.orden.desc()).limit(2)
        )
        resultado = []
        for fila in filas:
            c = fila.contenido
            detalles = [
                SeleccionPedido(
                    UUID(d["lote_id"]),
                    Decimal(d["cantidad_kg"]),
                    d["tipo_corte"],
                    d["tipo_empaque"],
                    Decimal(d["cantidad_hielo_kg"]),
                )
                for d in c["detalles"]
            ]
            resultado.append(
                (fila.orden, BorradorPedido(detalles, c["destino"], c["zona"]))
            )
        return resultado

    def eliminar_cambio(self, id: UUID, orden: int) -> None:
        self.bd.execute(delete(C).where(C.pedido_id == id, C.orden == orden))

    def destino(self, nombre: str, zona: str) -> UUID:
        id = uuid4()
        self.bd.add(D(id=id, nombre=nombre, zona=zona))
        self.bd.flush()
        return id

    def guardar_detalles(self, id: UUID, detalles: list[DetallePedido]) -> None:
        for detalle in detalles:
            d = detalle.seleccion
            self.bd.add(
                X(
                    id=uuid4(),
                    pedido_id=id,
                    lote_id=d.lote_id,
                    cantidad_kg=d.cantidad_kg,
                    precio_unitario=detalle.precio_unitario,
                    tipo_corte=d.tipo_corte,
                    tipo_empaque=d.tipo_empaque,
                    cantidad_hielo_kg=d.cantidad_hielo_kg,
                    costo_adicional=detalle.costo_adicional,
                )
            )
        self.bd.flush()

    def detalles(self, id: UUID) -> list[DetallePedido]:
        consulta = (
            select(X, E.nombre)
            .join(L, L.id == X.lote_id)
            .join(E, E.id == L.especie_id)
            .where(X.pedido_id == id)
            .order_by(X.lote_id)
        )
        return [
            DetallePedido(
                SeleccionPedido(
                    x.lote_id,
                    x.cantidad_kg,
                    x.tipo_corte,
                    x.tipo_empaque,
                    x.cantidad_hielo_kg,
                ),
                especie,
                x.precio_unitario,
                x.costo_adicional,
            )
            for x, especie in self.bd.execute(consulta)
        ]

    def guardar_historial(self, id: UUID, cambio: HistorialPedido) -> None:
        self.bd.add(
            H(
                id=cambio.id,
                pedido_id=id,
                usuario_id=cambio.usuario_id,
                estado=cambio.estado.value,
                fecha=cambio.fecha,
            )
        )
        self.bd.flush()

    def historial(self, id: UUID) -> list[HistorialPedido]:
        filas = self.bd.scalars(
            select(H).where(H.pedido_id == id).order_by(H.fecha, H.id)
        )
        return [
            HistorialPedido(f.id, f.usuario_id, EstadoPedido(f.estado), f.fecha)
            for f in filas
        ]
