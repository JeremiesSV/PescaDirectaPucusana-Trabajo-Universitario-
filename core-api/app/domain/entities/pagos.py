from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID


class MetodoPago(StrEnum):
    YAPE = "YAPE"
    PLIN = "PLIN"
    TRANSFERENCIA_BANCARIA = "TRANSFERENCIA_BANCARIA"
    EFECTIVO_CONTRA_ENTREGA = "EFECTIVO_CONTRA_ENTREGA"


class EstadoPago(StrEnum):
    PENDIENTE = "PENDIENTE"
    POR_CONFIRMAR = "POR_CONFIRMAR"
    CONFIRMADO = "CONFIRMADO"


@dataclass(frozen=True)
class Pago:
    id: UUID
    pedido_id: UUID
    importe: Decimal
    metodo: MetodoPago
    registrado_en: datetime
    confirmado_en: datetime | None = None

    @property
    def estado(self) -> EstadoPago:
        return EstadoPago.CONFIRMADO if self.confirmado_en else EstadoPago.POR_CONFIRMAR


@dataclass(frozen=True)
class VistaPago:
    importe: Decimal
    estado: EstadoPago
    metodo: MetodoPago | None = None
    registrado_en: datetime | None = None
    confirmado_en: datetime | None = None
