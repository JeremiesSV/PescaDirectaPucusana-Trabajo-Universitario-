from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True)
class NodoLogistico:
    id: UUID
    nombre: str
    zona: str
    latitud: Decimal
    longitud: Decimal


@dataclass(frozen=True)
class AristaLogistica:
    id: UUID
    origen_id: UUID
    destino_id: UUID
    distancia_km: Decimal


@dataclass(frozen=True)
class RutaDistribucion:
    nodos: list[NodoLogistico]
    distancia_km: Decimal


@dataclass(frozen=True)
class Despacho:
    id: UUID
    ruta: RutaDistribucion
    fecha_salida: datetime
    fecha_entrega: datetime | None


@dataclass(frozen=True)
class SeguimientoLogistico:
    ruta: RutaDistribucion | None
    despacho: Despacho | None
    costo_flete: Decimal | None
