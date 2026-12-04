from typing import Annotated, cast

from fastapi import APIRouter, Cookie, Request, Response

from app.application.services.autenticacion import ResultadoAutenticacion
from app.config import Configuracion
from app.domain.errores import CredencialesInvalidas
from app.presentation.dependencias import Credencial, ServiciosAPI
from app.presentation.schemas.auth import Acceso, InicioSesion, Registro, UsuarioPublico

router = APIRouter(prefix="/auth", tags=["Autenticación"])
_COOKIE = "pdp_refresh"
_RUTA_COOKIE = "/api/v1/auth"
Refresh = Annotated[str | None, Cookie(alias=_COOKIE)]


def _acceso(
    resultado: ResultadoAutenticacion, peticion: Request, respuesta: Response
) -> Acceso:
    config = cast(Configuracion, peticion.app.state.config)
    respuesta.set_cookie(
        _COOKIE,
        resultado.refresh_token,
        expires=resultado.vencimiento,
        httponly=True,
        secure=config.cookie_secure,
        samesite="strict",
        path=_RUTA_COOKIE,
    )
    return Acceso(access_token=resultado.access_token)


@router.post("/registro", response_model=UsuarioPublico, status_code=201)
def registrar(datos: Registro, servicios: ServiciosAPI) -> UsuarioPublico:
    usuario = servicios.usuarios.registrar(
        datos.nombre,
        datos.correo,
        datos.contrasena,
        datos.rol,
        datos.telefono,
    )
    return UsuarioPublico.model_validate(usuario)


@router.post("/login", response_model=Acceso)
def iniciar_sesion(
    datos: InicioSesion, peticion: Request, respuesta: Response, servicios: ServiciosAPI
) -> Acceso:
    agente = peticion.headers.get("User-Agent", "").replace("\x00", "")
    resultado = servicios.autenticacion.iniciar_sesion(
        datos.correo, datos.contrasena, agente
    )
    return _acceso(resultado, peticion, respuesta)


@router.post("/refresh", response_model=Acceso)
def renovar(
    peticion: Request,
    respuesta: Response,
    servicios: ServiciosAPI,
    pdp_refresh: Refresh = None,
) -> Acceso:
    if not pdp_refresh:
        raise CredencialesInvalidas
    return _acceso(servicios.autenticacion.renovar(pdp_refresh), peticion, respuesta)


@router.post("/logout", status_code=204)
def cerrar_sesion(
    peticion: Request,
    respuesta: Response,
    credencial: Credencial,
    servicios: ServiciosAPI,
    pdp_refresh: Refresh = None,
) -> None:
    servicios.autenticacion.cerrar_sesion(
        credencial.credentials if credencial else None, pdp_refresh
    )
    config = cast(Configuracion, peticion.app.state.config)
    respuesta.delete_cookie(
        _COOKIE,
        path=_RUTA_COOKIE,
        secure=config.cookie_secure,
        httponly=True,
        samesite="strict",
    )
