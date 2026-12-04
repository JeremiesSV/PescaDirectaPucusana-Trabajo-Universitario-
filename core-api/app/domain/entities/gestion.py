from dataclasses import dataclass
from datetime import datetime
from typing import Generic, TypeVar
from uuid import UUID

T = TypeVar("T")


@dataclass(frozen=True)
class Pagina(Generic[T]):
    items: list[T]
    total: int
    pagina: int
    tamano: int


@dataclass(frozen=True)
class Embarcacion:
    id: UUID
    pescador_id: UUID
    nombre: str
    matricula: str
    estado_operativo: str = "Registrada"


@dataclass(frozen=True)
class RegistroAuditoria:
    id: UUID
    usuario_id: UUID
    accion: str
    tipo_entidad: str
    entidad_id: UUID
    descripcion: str
    fecha: datetime
