from datetime import datetime
from typing import Annotated, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

from app.domain.entities.usuario import RolUsuario
from app.presentation.schemas.auth import DatosCuenta, Telefono

T = TypeVar("T")
Texto = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=120, pattern=r"^[^\x00]+$"
    ),
]
Matricula = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=40, pattern=r"^[^\x00]+$"
    ),
]
Clave = Annotated[str, StringConstraints(min_length=1, max_length=128)]


class Perfil(DatosCuenta):
    model_config = ConfigDict(extra="forbid")
    telefono: Telefono | None

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, valor: str | None) -> str | None:
        if valor is not None and "\x00" in valor:
            raise ValueError("Caracteres inválidos.")
        return valor


class CambioContrasena(BaseModel):
    model_config = ConfigDict(extra="forbid")
    contrasena_actual: Clave
    contrasena_nueva: Clave


class GestionUsuario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rol: RolUsuario
    activo: bool


class DatosEmbarcacion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nombre: Texto
    matricula: Matricula

    @field_validator("matricula")
    @classmethod
    def normalizar_matricula(cls, valor: str) -> str:
        matricula = valor.upper()
        if len(matricula) > 40:
            raise ValueError("La matrícula supera 40 caracteres.")
        return matricula


class EmbarcacionPublica(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    pescador_id: UUID
    nombre: str
    matricula: str
    estado_operativo: str


class AuditoriaPublica(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    usuario_id: UUID
    accion: str
    tipo_entidad: str
    entidad_id: UUID
    descripcion: str
    fecha: datetime


class PaginaPublica(BaseModel, Generic[T]):
    model_config = ConfigDict(from_attributes=True)
    items: list[T]
    total: int
    pagina: int
    tamano: int
