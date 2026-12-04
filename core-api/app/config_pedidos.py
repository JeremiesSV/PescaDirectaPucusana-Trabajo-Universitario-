from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Importe = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
Distancia = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=3)]
Zona = Annotated[str, Field(min_length=1, max_length=100)]
Opcion = Annotated[str, Field(min_length=1, max_length=80)]


class ZonaFlete(BaseModel):
    model_config = ConfigDict(extra="forbid")
    estrategia: Literal["distancia_peso", "fijo"]
    distancia_km: Distancia
    base: Importe
    por_km: Importe = Decimal(0)
    por_kg: Importe = Decimal(0)


class ParametrosPedidos(BaseModel):
    model_config = ConfigDict(extra="forbid")
    zonas: dict[Zona, ZonaFlete] = Field(default_factory=dict)
    corte: dict[Opcion, Importe] = Field(
        default_factory=lambda: {"Sin corte": Decimal(0)}
    )
    empaque: dict[Opcion, Importe] = Field(
        default_factory=lambda: {"Estándar": Decimal(0)}
    )
    hielo: Importe | None = None
