from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from app.domain.errores import TransicionInvalida


class EstadoLote(StrEnum):
    REGISTRADO = "REGISTRADO"
    PUBLICADO = "PUBLICADO"
    AGOTADO = "AGOTADO"
    RETIRADO = "RETIRADO"


_TRANSICIONES = {
    EstadoLote.REGISTRADO: {EstadoLote.PUBLICADO, EstadoLote.RETIRADO},
    EstadoLote.PUBLICADO: {EstadoLote.AGOTADO, EstadoLote.RETIRADO},
    EstadoLote.AGOTADO: {EstadoLote.PUBLICADO, EstadoLote.RETIRADO},
    EstadoLote.RETIRADO: set(),
}


@dataclass(frozen=True)
class LotePesca:
    id: UUID
    desembarque_id: UUID
    especie_id: UUID
    pescador_id: UUID
    peso_inicial_kg: Decimal
    precio_kg: Decimal
    estado: EstadoLote
    fecha_registro: datetime

    def validar_transicion(self, destino: EstadoLote) -> None:
        if destino not in _TRANSICIONES[self.estado]:
            raise TransicionInvalida


@dataclass(frozen=True)
class Inventario:
    id: UUID
    lote_id: UUID
    cantidad_fisica: Decimal
    cantidad_comprometida: Decimal

    @property
    def cantidad_disponible(self) -> Decimal:
        return self.cantidad_fisica - self.cantidad_comprometida


class TipoMovimiento(StrEnum):
    INGRESO = "INGRESO"
    COMPROMISO = "COMPROMISO"
    LIBERACION = "LIBERACION"
    DESPACHO = "DESPACHO"
    AJUSTE_ENTRADA = "AJUSTE_ENTRADA"
    AJUSTE_SALIDA = "AJUSTE_SALIDA"


@dataclass(frozen=True)
class MovimientoInventario:
    id: UUID
    inventario_id: UUID
    tipo: TipoMovimiento
    cantidad: Decimal
    fecha: datetime
    pedido_id: UUID | None = None


@dataclass(frozen=True)
class Captura:
    lote: LotePesca
    inventario: Inventario
    especie: str
    embarcacion_id: UUID
    embarcacion: str
    matricula: str
    fecha_desembarque: datetime | None


@dataclass(frozen=True)
class OfertaCatalogo:
    id: UUID
    especie: str
    embarcacion: str
    precio_kg: Decimal
    cantidad_disponible: Decimal
    fecha_desembarque: datetime | None
    pescador_id: UUID | None = None
