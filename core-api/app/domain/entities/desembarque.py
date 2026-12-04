from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from app.domain.patterns.estado_turno import EstadoTurno


@dataclass(frozen=True)
class TurnoDesembarque:
    id: UUID
    embarcacion_id: UUID
    embarcacion: str
    matricula: str
    orden: int
    estado: EstadoTurno
    fecha_solicitud: datetime
    fecha_inicio: datetime | None = None
    fecha_fin: datetime | None = None
    posicion: int | None = None


@dataclass(frozen=True)
class Especie:
    id: UUID
    nombre: str
    categoria: str
    activa: bool


@dataclass(frozen=True)
class RestriccionEspecie:
    id: UUID
    especie_id: UUID
    fecha_inicio: date
    fecha_fin: date
    motivo: str
    vigente: bool
