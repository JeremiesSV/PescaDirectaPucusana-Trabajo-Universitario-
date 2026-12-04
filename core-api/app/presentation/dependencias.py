from collections.abc import Callable
from typing import Annotated, cast

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.composicion import Servicios
from app.domain.entities.usuario import RolUsuario, Usuario
from app.domain.errores import CredencialesInvalidas, SinPermiso

_bearer = HTTPBearer(auto_error=False)
Credencial = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


def obtener_servicios(peticion: Request) -> Servicios:
    return cast(Servicios, peticion.app.state.servicios)


ServiciosAPI = Annotated[Servicios, Depends(obtener_servicios)]


def usuario_actual(credencial: Credencial, servicios: ServiciosAPI) -> Usuario:
    if credencial is None:
        raise CredencialesInvalidas
    return servicios.autenticacion.autenticar(credencial.credentials)


UsuarioActual = Annotated[Usuario, Depends(usuario_actual)]


def requiere_roles(*roles: RolUsuario) -> Callable[[Usuario], Usuario]:
    def comprobar(usuario: UsuarioActual) -> Usuario:
        if not any(usuario.tiene_rol(rol) for rol in roles):
            raise SinPermiso
        return usuario

    return comprobar
