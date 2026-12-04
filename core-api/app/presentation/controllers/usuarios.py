from fastapi import APIRouter, Depends

from app.domain.entities.usuario import RolUsuario
from app.presentation.dependencias import ServiciosAPI, UsuarioActual, requiere_roles
from app.presentation.schemas.auth import ResumenUsuarios, UsuarioPublico

router = APIRouter()


@router.get("/usuarios/yo", tags=["Usuarios"], response_model=UsuarioPublico)
def consultar_cuenta(usuario: UsuarioActual) -> UsuarioPublico:
    return UsuarioPublico.model_validate(usuario)


@router.get(
    "/administracion/resumen-usuarios",
    tags=["Administración"],
    response_model=ResumenUsuarios,
    dependencies=[Depends(requiere_roles(RolUsuario.ADMINISTRADOR))],
)
def resumen_usuarios(servicios: ServiciosAPI) -> ResumenUsuarios:
    return ResumenUsuarios.model_validate(servicios.usuarios.resumen())
