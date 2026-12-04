from typing import Annotated, Literal
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ValidationError

_bearer = HTTPBearer(auto_error=False)
Credencial = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


class Identidad(BaseModel):
    usuario_id: UUID
    rol: Literal["PESCADOR", "RESTAURANTE", "ADMINISTRADOR"]


async def interno(request: Request, metodo: str, ruta: str, **kwargs) -> httpx.Response:
    try:
        respuesta = await request.app.state.core.request(metodo, "/internal/v1" + ruta, **kwargs)
    except httpx.HTTPError as error:
        raise HTTPException(503, "No se pudo comprobar la operación con la API principal.") from error
    if respuesta.status_code >= 500 or respuesta.headers.get("X-Servicio-Rechazado") == "1":
        raise HTTPException(503, "No se pudo comprobar la operación con la API principal.")
    return respuesta


async def identificar(request: Request, credencial: Credencial) -> Identidad:
    if credencial is None:
        raise HTTPException(401, "Credenciales inválidas")
    r = await interno(request, "POST", "/sesiones/validar", headers={
        "Authorization": "Bearer " + credencial.credentials,
    })
    if r.status_code == 401:
        raise HTTPException(401, "Credenciales inválidas")
    if r.status_code == 403:
        raise HTTPException(403, "La cuenta está deshabilitada.")
    if r.status_code != 200:
        raise HTTPException(503, "No se pudo comprobar la sesión.")
    try:
        return Identidad.model_validate_json(r.content)
    except ValidationError as error:
        raise HTTPException(503, "No se pudo comprobar la sesión.") from error


Actor = Annotated[Identidad, Depends(identificar)]


async def requiere_restaurante(actor: Actor) -> Identidad:
    if actor.rol != "RESTAURANTE":
        raise HTTPException(403, "Solo los restaurantes pueden gestionar suscripciones.")
    return actor


Restaurante = Annotated[Identidad, Depends(requiere_restaurante)]
