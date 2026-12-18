from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.domain.entities.pagos import MetodoPago, Pago
from app.infrastructure.database.modelos import PagoORM


class PagosSQL:
    def __init__(self, bd: Session) -> None:
        self.bd = bd

    def obtener(self, pedido_id: UUID) -> Pago | None:
        fila = self.bd.scalar(select(PagoORM).where(PagoORM.pedido_id == pedido_id))
        if fila is None:
            return None
        return Pago(
            fila.id,
            fila.pedido_id,
            fila.importe,
            MetodoPago(fila.metodo),
            fila.registrado_en,
            fila.confirmado_en,
        )

    def insertar(self, pago: Pago) -> None:
        self.bd.add(
            PagoORM(
                id=pago.id,
                pedido_id=pago.pedido_id,
                importe=pago.importe,
                metodo=pago.metodo.value,
                registrado_en=pago.registrado_en,
            )
        )

    def confirmar(self, id: UUID, fecha: datetime) -> None:
        self.bd.execute(
            update(PagoORM).where(PagoORM.id == id).values(confirmado_en=fecha)
        )
