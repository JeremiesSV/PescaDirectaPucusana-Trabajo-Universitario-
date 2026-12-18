from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.domain.entities.pagos import Pago


class RepositorioPagos(Protocol):
    def obtener(self, pedido_id: UUID) -> Pago | None: ...
    def insertar(self, pago: Pago) -> None: ...
    def confirmar(self, id: UUID, fecha: datetime) -> None: ...
