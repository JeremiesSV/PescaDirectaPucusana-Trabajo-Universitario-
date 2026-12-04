import asyncio
import logging
import os
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from typing import Annotated
from uuid import UUID, uuid4

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from servicio.base import conectar
from servicio.identidad import Actor, Restaurante, interno
from servicio.mensajes import Consumidor

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def vida(app: FastAPI) -> AsyncIterator[None]:
    secreto = os.environ.get("INTERNAL_AUTH_SECRET", "")
    if len(secreto.encode()) < 32 or secreto.startswith("CAMBIAR_"):
        raise RuntimeError("Se requiere un secreto interno independiente.")
    app.state.bd = conectar()
    consumidor = Consumidor(app.state.bd)
    app.state.consumidor = consumidor
    async with httpx.AsyncClient(base_url="http://core-api:8000", timeout=3,
                                 headers={"X-Servicio-Clave": secreto}, trust_env=False) as core:
        app.state.core = core
        tarea = asyncio.create_task(consumidor.iniciar())
        try:
            yield
        finally:
            tarea.cancel()
            with suppress(asyncio.CancelledError):
                await tarea
            await app.state.bd.dispose()


app = FastAPI(title="Notificaciones de Pesca Directa Pucusana", lifespan=vida,
              docs_url=None, redoc_url=None, openapi_url=None)
Pagina = Annotated[int, Query(ge=1, le=2147483647)]
Tamano = Annotated[int, Query(ge=1, le=100)]


def bd_actual(request: Request) -> AsyncEngine:
    return request.app.state.bd


Base = Annotated[AsyncEngine, Depends(bd_actual)]


def _error(estado: int, mensaje: str) -> JSONResponse:
    codigos = {401: "CREDENCIALES_INVALIDAS", 403: "SIN_PERMISO", 404: "NO_ENCONTRADO",
               422: "VALIDACION", 503: "SERVICIO_NO_DISPONIBLE"}
    return JSONResponse({"codigo": codigos.get(estado, "ERROR_INTERNO"), "mensaje": mensaje, "detalles": []},
                        status_code=estado)


@app.exception_handler(HTTPException)
async def error_http(request: Request, exc: HTTPException) -> JSONResponse:
    return _error(exc.status_code, str(exc.detail))


@app.exception_handler(RequestValidationError)
async def error_validacion(request: Request, exc: RequestValidationError) -> JSONResponse:
    return _error(422, "Revisa los datos de la solicitud.")


@app.middleware("http")
async def observar(request: Request, siguiente):
    candidato = request.headers.get("X-Correlacion-Id", "")
    correlacion = candidato if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", candidato) else str(uuid4())
    try:
        respuesta = await siguiente(request)
    except Exception:
        respuesta = _error(503, "El servicio de notificaciones no está disponible.")
    respuesta.headers["X-Correlacion-Id"] = correlacion
    respuesta.headers["Cache-Control"] = "no-store"
    log.info('{"servicio":"notifications","correlacion_id":"%s","estado_http":%s}',
             correlacion, respuesta.status_code)
    return respuesta


@app.get("/salud")
async def salud(request: Request, bd: Base) -> JSONResponse:
    try:
        async with bd.connect() as cn:
            await cn.execute(text("SELECT 1 FROM eventos_procesados LIMIT 1"))
        postgres = "ok"
    except SQLAlchemyError:
        postgres = "error"
    mensajeria = "ok" if request.app.state.consumidor.disponible else "error"
    estado = "ok" if postgres == mensajeria == "ok" else "error"
    return JSONResponse({"estado": estado, "servicio": "notifications",
                         "dependencias": {"postgres": postgres, "rabbitmq": mensajeria}},
                        status_code=200 if estado == "ok" else 503)


@app.get("/especies")
async def especies(request: Request, actor: Restaurante, bd: Base, pagina: Pagina = 1, tamano: Tamano = 20):
    r = await interno(request, "GET", "/especies", params={"pagina": pagina, "tamano": tamano})
    if r.status_code != 200:
        raise HTTPException(503, "No se pudo consultar el catálogo de especies.")
    resultado = r.json()
    ids = [UUID(e["id"]) for e in resultado["items"]]
    async with bd.connect() as cn:
        activas = set((await cn.execute(text(
            "SELECT especie_id FROM suscripciones WHERE usuario_id=:usuario AND activa AND especie_id=ANY(:ids)"
        ), {"usuario": actor.usuario_id, "ids": ids})).scalars())
    for especie, id in zip(resultado["items"], ids, strict=True):
        especie["suscrita"] = id in activas
    return resultado


@app.get("/suscripciones")
async def suscripciones(request: Request, actor: Restaurante, bd: Base, pagina: Pagina = 1, tamano: Tamano = 20):
    async with bd.connect() as cn:
        parametros = {"usuario": actor.usuario_id, "offset": (pagina - 1) * tamano, "tamano": tamano}
        total = await cn.scalar(text("SELECT count(*) FROM suscripciones WHERE usuario_id=:usuario AND activa"), parametros)
        filas = (await cn.execute(text(
            "SELECT id, especie_id, activa FROM suscripciones WHERE usuario_id=:usuario AND activa "
            "ORDER BY especie_id LIMIT :tamano OFFSET :offset"
        ), parametros)).mappings()
        items = [dict(fila) for fila in filas]
    if items:
        r = await interno(request, "POST", "/especies/nombres", json=[str(s["especie_id"]) for s in items])
        if r.status_code != 200:
            raise HTTPException(503, "No se pudieron identificar las especies suscritas.")
        nombres = r.json()
        for s in items:
            s["especie_nombre"] = nombres.get(str(s["especie_id"]))
    return {"items": items, "total": total, "pagina": pagina, "tamano": tamano}


@app.put("/suscripciones/{especie}", status_code=204)
async def suscribir(especie: UUID, request: Request, actor: Restaurante, bd: Base) -> None:
    r = await interno(request, "GET", f"/especies/{especie}")
    if r.status_code == 404:
        raise HTTPException(404, "La especie activa no existe.")
    if r.status_code != 200:
        raise HTTPException(503, "No se pudo comprobar la especie.")
    async with bd.begin() as cn:
        await cn.execute(text(
            "INSERT INTO suscripciones (id, usuario_id, especie_id, activa) VALUES (:id, :usuario, :especie, true) "
            "ON CONFLICT (usuario_id, especie_id) DO UPDATE SET activa=true"
        ), {"id": uuid4(), "usuario": actor.usuario_id, "especie": especie})


@app.delete("/suscripciones/{especie}", status_code=204)
async def cancelar(especie: UUID, actor: Restaurante, bd: Base) -> None:
    async with bd.begin() as cn:
        await cn.execute(text("UPDATE suscripciones SET activa=false WHERE usuario_id=:usuario AND especie_id=:especie"),
                         {"usuario": actor.usuario_id, "especie": especie})


@app.get("/notificaciones/contador")
async def contador(actor: Actor, bd: Base) -> dict[str, int]:
    async with bd.connect() as cn:
        total = await cn.scalar(text("SELECT count(*) FROM notificaciones WHERE usuario_id=:usuario AND NOT leida"),
                                {"usuario": actor.usuario_id})
    return {"pendientes": total}


@app.get("/notificaciones")
async def notificaciones(actor: Actor, bd: Base, pagina: Pagina = 1, tamano: Tamano = 20, leida: bool | None = None):
    async with bd.connect() as cn:
        parametros = {"usuario": actor.usuario_id, "offset": (pagina - 1) * tamano, "tamano": tamano, "leida": leida}
        total = await cn.scalar(text(
            "SELECT count(*) FROM notificaciones WHERE usuario_id=:usuario "
            "AND (CAST(:leida AS boolean) IS NULL OR leida=:leida)"
        ), parametros)
        filas = (await cn.execute(text(
            "SELECT id, titulo, mensaje, leida, fecha FROM notificaciones WHERE usuario_id=:usuario "
            "AND (CAST(:leida AS boolean) IS NULL OR leida=:leida) ORDER BY fecha DESC, id DESC "
            "LIMIT :tamano OFFSET :offset"
        ), parametros)).mappings()
        return {"items": [dict(fila) for fila in filas], "total": total, "pagina": pagina, "tamano": tamano}


@app.put("/notificaciones/{id}/lectura", status_code=204)
async def leer(id: UUID, actor: Actor, bd: Base) -> None:
    async with bd.begin() as cn:
        resultado = await cn.scalar(text(
            "UPDATE notificaciones SET leida=true WHERE id=:id AND usuario_id=:usuario RETURNING id"
        ), {"id": id, "usuario": actor.usuario_id})
        if resultado is None:
            raise HTTPException(404, "La notificación no existe.")
