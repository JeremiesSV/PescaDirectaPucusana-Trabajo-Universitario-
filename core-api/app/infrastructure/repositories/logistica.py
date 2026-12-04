from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.domain.entities.logistica import (
    AristaLogistica,
    Despacho,
    NodoLogistico,
    RutaDistribucion,
)
from app.infrastructure.database.modelos import DestinoORM
from app.infrastructure.database.modelos_logistica import (
    AristaORM,
    DespachoORM,
    RutaORM,
)


def _nodo(fila: DestinoORM) -> NodoLogistico:
    assert fila.latitud is not None and fila.longitud is not None
    return NodoLogistico(fila.id, fila.nombre, fila.zona, fila.latitud, fila.longitud)


class LogisticaSQL:
    def __init__(self, bd: Session) -> None:
        self.bd = bd

    def red(self) -> tuple[list[NodoLogistico], list[AristaLogistica]]:
        aristas = list(self.bd.scalars(select(AristaORM).order_by(AristaORM.id)))
        nodos = self.bd.scalars(
            select(DestinoORM)
            .where(DestinoORM.latitud.is_not(None), DestinoORM.longitud.is_not(None))
            .order_by(DestinoORM.id)
        )
        return [_nodo(n) for n in nodos], [
            AristaLogistica(a.id, a.origen_id, a.destino_id, a.distancia_km)
            for a in aristas
        ]

    def guardar_nodo(self, nodo: NodoLogistico, *, crear: bool) -> bool:
        if crear:
            self.bd.add(
                DestinoORM(
                    id=nodo.id,
                    nombre=nodo.nombre,
                    zona=nodo.zona,
                    latitud=nodo.latitud,
                    longitud=nodo.longitud,
                )
            )
            return True
        fila = self.bd.get(DestinoORM, nodo.id, with_for_update=True)
        if fila is None:
            return False
        fila.nombre = nodo.nombre
        fila.zona = nodo.zona
        fila.latitud = nodo.latitud
        fila.longitud = nodo.longitud
        return True

    def guardar_arista(self, arista: AristaLogistica) -> UUID:
        return self.bd.execute(
            insert(AristaORM)
            .values(
                id=arista.id,
                origen_id=arista.origen_id,
                destino_id=arista.destino_id,
                distancia_km=arista.distancia_km,
            )
            .on_conflict_do_update(
                constraint="uq_aristas_extremos",
                set_={"distancia_km": arista.distancia_km},
            )
            .returning(AristaORM.id)
        ).scalar_one()

    def quitar_arista(self, id: UUID) -> bool:
        return (
            self.bd.scalar(
                delete(AristaORM).where(AristaORM.id == id).returning(AristaORM.id)
            )
            is not None
        )

    def despacho(self, pedido_id: UUID) -> Despacho | None:
        fila = self.bd.execute(
            select(DespachoORM, RutaORM)
            .join(RutaORM, RutaORM.id == DespachoORM.ruta_id)
            .where(DespachoORM.pedido_id == pedido_id)
        ).one_or_none()
        if fila is None:
            return None
        despacho, ruta = fila
        nodos = [
            NodoLogistico(
                UUID(n["id"]),
                n["nombre"],
                n["zona"],
                Decimal(n["latitud"]),
                Decimal(n["longitud"]),
            )
            for n in ruta.nodos
        ]
        return Despacho(
            despacho.id,
            RutaDistribucion(nodos, ruta.distancia_km),
            despacho.fecha_salida,
            despacho.fecha_entrega,
        )

    def despachar(
        self, pedido_id: UUID, ruta: RutaDistribucion, ahora: datetime
    ) -> None:
        ruta_id = uuid4()
        self.bd.add(
            RutaORM(
                id=ruta_id,
                origen_id=ruta.nodos[0].id,
                destino_id=ruta.nodos[-1].id,
                distancia_km=ruta.distancia_km,
                nodos=[
                    {
                        "id": str(n.id),
                        "nombre": n.nombre,
                        "zona": n.zona,
                        "latitud": str(n.latitud),
                        "longitud": str(n.longitud),
                    }
                    for n in ruta.nodos
                ],
            )
        )
        self.bd.flush()
        self.bd.add(
            DespachoORM(
                id=uuid4(),
                pedido_id=pedido_id,
                ruta_id=ruta_id,
                estado="EN_TRANSITO",
                fecha_salida=ahora,
            )
        )

    def entregar(self, pedido_id: UUID, ahora: datetime) -> None:
        self.bd.execute(
            update(DespachoORM)
            .where(DespachoORM.pedido_id == pedido_id)
            .values(estado="ENTREGADO", fecha_entrega=ahora)
        )
