from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.entities.pedidos import (
    BorradorPedido,
    EstadoPedido,
    HistorialPedido,
    Pedido,
    SeleccionPedido,
)
from app.presentation.schemas.lotes import Peso

Hielo = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=3)]


class DetalleEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lote_id: UUID
    cantidad_kg: Peso
    tipo_corte: str = Field(min_length=1, max_length=80)
    tipo_empaque: str = Field(min_length=1, max_length=80)
    cantidad_hielo_kg: Hielo = Decimal(0)


class DatosBorrador(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    destino: str = Field(default="", max_length=200, pattern=r"^[^\x00]*$")
    zona: str = Field(default="", max_length=100, pattern=r"^[^\x00]*$")
    detalles: list[DetalleEntrada] = Field(default_factory=list, max_length=100)

    def convertir(self) -> BorradorPedido:
        return BorradorPedido(
            [SeleccionPedido(**d.model_dump()) for d in self.detalles],
            self.destino,
            self.zona,
        )


class CambioPedido(BaseModel):
    model_config = ConfigDict(extra="forbid")
    estado: EstadoPedido


class DetallePublico(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    seleccion: SeleccionPedido
    especie: str
    precio_unitario: Decimal
    costo_adicional: Decimal
    subtotal: Decimal


class ResumenPublico(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    detalles: list[DetallePublico]
    subtotal: Decimal
    servicios: Decimal
    costo_flete: Decimal | None
    total: Decimal | None


class VistaPublica(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    pedido: Pedido
    borrador: BorradorPedido
    resumen: ResumenPublico
    historial: list[HistorialPedido]
    puede_deshacer: bool


class OpcionesPedido(BaseModel):
    zonas: list[str]
    cortes: list[str]
    empaques: list[str]
    hielo: bool
