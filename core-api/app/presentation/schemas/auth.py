from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints, field_validator

from app.domain.entities.usuario import RolUsuario

Nombre = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
Telefono = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)
]
Correo = Annotated[EmailStr, StringConstraints(max_length=254)]


class DatosCuenta(BaseModel):
    nombre: Nombre
    correo: Correo

    @field_validator("nombre")
    @classmethod
    def validar_nombre(cls, valor: str) -> str:
        if "\x00" in valor:
            raise ValueError("Caracteres inválidos.")
        return valor


class Registro(DatosCuenta):
    model_config = ConfigDict(extra="forbid")
    contrasena: Annotated[str, StringConstraints(min_length=10, max_length=128)]
    rol: RolUsuario
    telefono: Telefono | None = None

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, valor: str | None) -> str | None:
        if valor and "\x00" in valor:
            raise ValueError("Caracteres inválidos.")
        return valor


class InicioSesion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    correo: Correo
    contrasena: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class UsuarioPublico(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    nombre: str
    correo: str
    rol: RolUsuario
    activo: bool
    telefono: str | None
    fecha_creacion: datetime
    fecha_actualizacion: datetime


class Acceso(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ResumenUsuarios(BaseModel):
    total: int
    activos: int
    inactivos: int
    por_rol: dict[RolUsuario, int]
