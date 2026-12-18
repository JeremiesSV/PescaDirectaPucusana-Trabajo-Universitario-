import json
import logging
import re
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError
from starlette.responses import JSONResponse

from app.composicion import preparar_servicios
from app.config import Configuracion, obtener_configuracion
from app.infrastructure.database.conexion import crear_motor
from app.presentation.controllers import (
    auth,
    desembarque,
    documentacion,
    gestion,
    interno,
    logistica,
    lotes,
    pagos,
    pedidos,
    reportes,
    usuarios,
)
from app.presentation.errores import error, registrar_errores

_VERSION = "0.1.0"
_log = logging.getLogger("uvicorn.error")


def crear_app(config: Configuracion, motor: Engine | None = None) -> FastAPI:
    bd = motor if motor is not None else crear_motor(config.url_bd)

    @asynccontextmanager
    async def ciclo(app: FastAPI) -> AsyncIterator[None]:
        app.state.servicios = preparar_servicios(config, bd)
        try:
            yield
        finally:
            if motor is None:
                bd.dispose()

    desarrollo = config.app_env != "production"
    app = FastAPI(
        title="Pesca Directa Pucusana",
        version=_VERSION,
        lifespan=ciclo,
        docs_url=None,
        swagger_ui_oauth2_redirect_url="/api/v1/docs/oauth2-redirect"
        if desarrollo
        else None,
        redoc_url=None,
        openapi_url="/api/v1/openapi.json" if desarrollo else None,
    )
    app.state.config = config
    registrar_errores(app)
    if config.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=config.cors_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["Authorization", "Content-Type", "X-Correlacion-Id"],
            expose_headers=["X-Correlacion-Id"],
        )

    @app.middleware("http")
    async def observar(
        peticion: Request, continuar: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        candidato = peticion.headers.get("X-Correlacion-Id", "")
        correlacion = (
            candidato
            if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", candidato)
            else str(uuid4())
        )
        peticion.state.correlacion_id = correlacion
        try:
            respuesta = await continuar(peticion)
        except Exception:
            respuesta = error(500, "ERROR_INTERNO", "Ocurrió un error interno.")
        respuesta.headers["X-Correlacion-Id"] = correlacion
        if peticion.url.path.startswith("/api/v1/auth/"):
            respuesta.headers["Cache-Control"] = "no-store"
        _log.log(
            logging.ERROR if respuesta.status_code >= 500 else logging.INFO,
            json.dumps(
                {
                    "evento": "solicitud_http",
                    "correlacion_id": correlacion,
                    "estado_http": respuesta.status_code,
                }
            ),
        )
        return respuesta

    @app.get("/api/v1/salud", tags=["Operación"])
    def salud() -> JSONResponse:
        estado = "ok"
        try:
            with bd.connect() as conexion:
                conexion.execute(text("SELECT 1"))
        except SQLAlchemyError:
            estado = "error"
        return JSONResponse(
            {
                "estado": estado,
                "servicio": "core-api",
                "version": _VERSION,
                "dependencias": {"postgres": estado},
            },
            status_code=200 if estado == "ok" else 503,
        )

    if desarrollo:
        app.include_router(documentacion.router, prefix="/api/v1")
    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(usuarios.router, prefix="/api/v1")
    app.include_router(gestion.router, prefix="/api/v1")
    app.include_router(desembarque.router, prefix="/api/v1")
    app.include_router(lotes.router, prefix="/api/v1")
    app.include_router(pedidos.router, prefix="/api/v1")
    app.include_router(pagos.router, prefix="/api/v1")
    app.include_router(logistica.router, prefix="/api/v1")
    app.include_router(reportes.router, prefix="/api/v1")
    app.include_router(interno.router)
    return app


def iniciar() -> FastAPI:
    return crear_app(obtener_configuracion())
