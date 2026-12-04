from datetime import date
from typing import Annotated
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    ValidationInfo,
    field_validator,
)
from pydantic_core import PydanticCustomError

from app.domain.patterns.estado_turno import EstadoTurno
from app.presentation.schemas.gestion import Texto


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Solicitud(Entrada):
    embarcacion_id: UUID


class Transicion(Entrada):
    estado: EstadoTurno


class DatosEspecie(Entrada):
    nombre: Texto
    categoria: Texto
    activa: bool


class Periodo(Entrada):
    fecha_inicio: date
    fecha_fin: date
    motivo: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=1, max_length=500, pattern=r"^[^\x00]+$"
        ),
    ]

    @field_validator("fecha_fin")
    @classmethod
    def validar_periodo(cls, valor: date, info: ValidationInfo) -> date:
        inicio = info.data.get("fecha_inicio")
        if inicio is not None and inicio > valor:
            raise PydanticCustomError("periodo_invalido", "Periodo invalido")
        return valor
