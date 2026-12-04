from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.domain.entities.usuario import RolUsuario, Usuario
from app.presentation.dependencias import ServiciosAPI, UsuarioActual, requiere_roles
from app.presentation.schemas.auth import UsuarioPublico
from app.presentation.schemas.gestion import (
    AuditoriaPublica,
    CambioContrasena,
    DatosEmbarcacion,
    EmbarcacionPublica,
    GestionUsuario,
    PaginaPublica,
    Perfil,
)

router = APIRouter()
Administrador = Annotated[Usuario, Depends(requiere_roles(RolUsuario.ADMINISTRADOR))]
Pescador = Annotated[Usuario, Depends(requiere_roles(RolUsuario.PESCADOR))]
Supervisor = Annotated[
    Usuario, Depends(requiere_roles(RolUsuario.PESCADOR, RolUsuario.ADMINISTRADOR))
]
Pagina = Annotated[int, Query(ge=1, le=2147483647)]
Tamano = Annotated[int, Query(ge=1, le=100)]
Busqueda = Annotated[str, Query(max_length=120, pattern=r"^[^\x00]*$")]


@router.put("/usuarios/yo", tags=["Usuarios"], response_model=UsuarioPublico)
def actualizar_perfil(
    datos: Perfil, actor: UsuarioActual, servicios: ServiciosAPI
) -> UsuarioPublico:
    return UsuarioPublico.model_validate(
        servicios.perfiles.actualizar(actor, datos.nombre, datos.correo, datos.telefono)
    )


@router.put("/usuarios/yo/contrasena", tags=["Usuarios"], status_code=204)
def cambiar_contrasena(
    datos: CambioContrasena, actor: UsuarioActual, servicios: ServiciosAPI
) -> None:
    servicios.perfiles.cambiar_contrasena(
        actor, datos.contrasena_actual, datos.contrasena_nueva
    )


@router.get(
    "/administracion/usuarios",
    tags=["Administración"],
    response_model=PaginaPublica[UsuarioPublico],
)
def listar_usuarios(
    _actor: Administrador,
    servicios: ServiciosAPI,
    pagina: Pagina = 1,
    tamano: Tamano = 20,
    busqueda: Busqueda = "",
    rol: RolUsuario | None = None,
    activo: bool | None = None,
) -> PaginaPublica[UsuarioPublico]:
    return PaginaPublica[UsuarioPublico].model_validate(
        servicios.administracion.listar(busqueda.strip(), rol, activo, pagina, tamano)
    )


@router.put(
    "/administracion/usuarios/{usuario_id}",
    tags=["Administración"],
    response_model=UsuarioPublico,
)
def gestionar_usuario(
    usuario_id: UUID,
    datos: GestionUsuario,
    actor: Administrador,
    servicios: ServiciosAPI,
) -> UsuarioPublico:
    return UsuarioPublico.model_validate(
        servicios.administracion.actualizar(actor, usuario_id, datos.rol, datos.activo)
    )


@router.get(
    "/administracion/auditoria",
    tags=["Administración"],
    response_model=PaginaPublica[AuditoriaPublica],
)
def consultar_auditoria(
    _actor: Administrador,
    servicios: ServiciosAPI,
    pagina: Pagina = 1,
    tamano: Tamano = 20,
) -> PaginaPublica[AuditoriaPublica]:
    return PaginaPublica[AuditoriaPublica].model_validate(
        servicios.administracion.auditoria(pagina, tamano)
    )


@router.get(
    "/embarcaciones",
    tags=["Embarcaciones"],
    response_model=PaginaPublica[EmbarcacionPublica],
)
def listar_embarcaciones(
    actor: Supervisor,
    servicios: ServiciosAPI,
    pagina: Pagina = 1,
    tamano: Tamano = 20,
    busqueda: Busqueda = "",
) -> PaginaPublica[EmbarcacionPublica]:
    return PaginaPublica[EmbarcacionPublica].model_validate(
        servicios.embarcaciones.listar(actor, busqueda.strip(), pagina, tamano)
    )


@router.post(
    "/embarcaciones",
    tags=["Embarcaciones"],
    status_code=201,
    response_model=EmbarcacionPublica,
)
def registrar_embarcacion(
    datos: DatosEmbarcacion, actor: Pescador, servicios: ServiciosAPI
) -> EmbarcacionPublica:
    return EmbarcacionPublica.model_validate(
        servicios.embarcaciones.guardar(actor, datos.nombre, datos.matricula)
    )


@router.put(
    "/embarcaciones/{embarcacion_id}",
    tags=["Embarcaciones"],
    response_model=EmbarcacionPublica,
)
def cambiar_embarcacion(
    embarcacion_id: UUID,
    datos: DatosEmbarcacion,
    actor: Pescador,
    servicios: ServiciosAPI,
) -> EmbarcacionPublica:
    return EmbarcacionPublica.model_validate(
        servicios.embarcaciones.guardar(
            actor, datos.nombre, datos.matricula, embarcacion_id
        )
    )
