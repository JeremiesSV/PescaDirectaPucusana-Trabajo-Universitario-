from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class RolUsuario(StrEnum):
    PESCADOR = "PESCADOR"
    RESTAURANTE = "RESTAURANTE"
    ADMINISTRADOR = "ADMINISTRADOR"


@dataclass
class Usuario:
    id: UUID
    nombre: str
    correo: str
    password_hash: str = field(repr=False)
    rol: RolUsuario
    activo: bool
    telefono: str | None
    fecha_creacion: datetime
    fecha_actualizacion: datetime

    def tiene_rol(self, rol: RolUsuario) -> bool:
        return self.rol == rol
