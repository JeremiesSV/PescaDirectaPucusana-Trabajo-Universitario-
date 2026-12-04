from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.entities.lotes import EstadoLote, LotePesca, TipoMovimiento

Peso = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=3)]
Precio = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DatosLote(Entrada):
    desembarque_id: UUID
    especie_id: UUID
    peso_inicial_kg: Peso
    precio_kg: Precio


class CambioEstado(Entrada):
    estado: EstadoLote


class AjusteInventario(Entrada):
    tipo: TipoMovimiento
    cantidad: Peso


class InventarioPublico(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    lote_id: UUID
    cantidad_fisica: Decimal
    cantidad_comprometida: Decimal
    cantidad_disponible: Decimal


class CapturaPublica(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    lote: LotePesca
    inventario: InventarioPublico
    especie: str
    embarcacion_id: UUID
    embarcacion: str
    matricula: str
    fecha_desembarque: datetime | None
