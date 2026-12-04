from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from uuid import UUID


class EstadoPedido(StrEnum):
    BORRADOR = "BORRADOR"
    PENDIENTE = "PENDIENTE"
    CONFIRMADO = "CONFIRMADO"
    EN_PREPARACION = "EN_PREPARACION"
    EN_TRANSITO = "EN_TRANSITO"
    ENTREGADO = "ENTREGADO"
    RECHAZADO = "RECHAZADO"
    CANCELADO = "CANCELADO"


def moneda(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class SeleccionPedido:
    lote_id: UUID
    cantidad_kg: Decimal
    tipo_corte: str
    tipo_empaque: str
    cantidad_hielo_kg: Decimal


@dataclass(frozen=True)
class BorradorPedido:
    detalles: list[SeleccionPedido]
    destino: str = ""
    zona: str = ""

    def contenido(self) -> dict[str, object]:
        return {
            "destino": self.destino,
            "zona": self.zona,
            "detalles": [
                {
                    "lote_id": str(d.lote_id),
                    "cantidad_kg": str(d.cantidad_kg),
                    "tipo_corte": d.tipo_corte,
                    "tipo_empaque": d.tipo_empaque,
                    "cantidad_hielo_kg": str(d.cantidad_hielo_kg),
                }
                for d in self.detalles
            ],
        }


@dataclass(frozen=True)
class DetallePedido:
    seleccion: SeleccionPedido
    especie: str
    precio_unitario: Decimal
    costo_adicional: Decimal

    @property
    def subtotal(self) -> Decimal:
        return moneda(self.seleccion.cantidad_kg * self.precio_unitario)


@dataclass(frozen=True)
class ResumenPedido:
    detalles: list[DetallePedido]
    costo_flete: Decimal | None

    @property
    def subtotal(self) -> Decimal:
        return sum((d.subtotal for d in self.detalles), Decimal("0.00"))

    @property
    def servicios(self) -> Decimal:
        return sum((d.costo_adicional for d in self.detalles), Decimal("0.00"))

    @property
    def total(self) -> Decimal | None:
        if self.costo_flete is None:
            return None
        return self.subtotal + self.servicios + self.costo_flete


@dataclass(frozen=True)
class Pedido:
    id: UUID
    comprador_id: UUID
    pescador_id: UUID | None
    destino_id: UUID | None
    estado: EstadoPedido
    fecha_creacion: datetime
    costo_flete: Decimal | None


@dataclass(frozen=True)
class HistorialPedido:
    id: UUID
    usuario_id: UUID
    estado: EstadoPedido
    fecha: datetime


@dataclass(frozen=True)
class VistaPedido:
    pedido: Pedido
    borrador: BorradorPedido
    resumen: ResumenPedido
    historial: list[HistorialPedido]
    puede_deshacer: bool
