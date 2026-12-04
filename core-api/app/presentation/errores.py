from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

from app.domain.errores import (
    CantidadInvalida,
    ClaveActualInvalida,
    ClaveInvalida,
    CorreoDuplicado,
    CredencialesInvalidas,
    CuentaDeshabilitada,
    DesembarqueIncompleto,
    ErrorDominio,
    EspecieDuplicada,
    EspecieNoPublicable,
    InventarioInvalido,
    MatriculaDuplicada,
    PedidoInvalido,
    RangoPrecioInvalido,
    RecursoInexistente,
    SinPermiso,
    TransicionInvalida,
    TurnoActivo,
    TurnoFueraDeOrden,
)

_ESTADOS = {
    CredencialesInvalidas: 401,
    CuentaDeshabilitada: 403,
    SinPermiso: 403,
    CorreoDuplicado: 409,
    ClaveInvalida: 422,
    ClaveActualInvalida: 422,
    MatriculaDuplicada: 409,
    RecursoInexistente: 404,
    PedidoInvalido: 409,
    CantidadInvalida: 422,
    DesembarqueIncompleto: 409,
    InventarioInvalido: 409,
    RangoPrecioInvalido: 422,
    TurnoActivo: 409,
    TurnoFueraDeOrden: 409,
    TransicionInvalida: 409,
    EspecieDuplicada: 409,
    EspecieNoPublicable: 409,
}
_MENSAJES = {
    "periodo_invalido": "La fecha de fin debe ser igual o posterior al inicio.",
    "missing": "Este campo es obligatorio.",
    "string_too_short": "El texto es demasiado corto.",
    "string_too_long": "El texto es demasiado largo.",
    "too_long": "El valor supera la longitud permitida.",
    "enum": "Selecciona un rol válido.",
    "json_invalid": "El cuerpo debe ser JSON válido.",
    "extra_forbidden": "Este campo no está permitido.",
}


def error(
    estado: int, codigo: str, mensaje: str, detalles: list[dict[str, str]] | None = None
) -> JSONResponse:
    return JSONResponse(
        {"codigo": codigo, "mensaje": mensaje, "detalles": detalles or []},
        status_code=estado,
        headers={"WWW-Authenticate": "Bearer"} if estado == 401 else None,
    )


def registrar_errores(app: FastAPI) -> None:
    @app.exception_handler(ErrorDominio)
    async def dominio(_peticion: Request, exc: ErrorDominio) -> JSONResponse:
        estado = _ESTADOS.get(type(exc))
        if estado is None:
            return error(500, "ERROR_INTERNO", "Ocurrió un error interno.")
        detalles = [{"campo": exc.campo, "mensaje": exc.mensaje}] if exc.campo else None
        return error(estado, exc.codigo, exc.mensaje, detalles)

    @app.exception_handler(RequestValidationError)
    async def validacion(
        _peticion: Request, exc: RequestValidationError
    ) -> JSONResponse:
        detalles = []
        campos = {
            "nombre",
            "correo",
            "rol",
            "contrasena",
            "telefono",
            "matricula",
            "desembarque_id",
            "especie_id",
            "peso_inicial_kg",
            "precio_kg",
            "cantidad",
            "tipo",
            "precio_minimo",
            "precio_maximo",
            "disponible_minimo",
            "categoria",
            "activa",
            "estado",
            "fecha_inicio",
            "fecha_fin",
            "motivo",
            "contrasena_actual",
            "contrasena_nueva",
            "busqueda",
            "activo",
            "pagina",
            "tamano",
        }
        for item in exc.errors():
            ubicacion = item["loc"][-1]
            campo = ubicacion if ubicacion in campos else "solicitud"
            defecto = (
                "Ingresa un correo válido." if campo == "correo" else "Valor inválido."
            )
            detalles.append(
                {"campo": campo, "mensaje": _MENSAJES.get(item["type"], defecto)}
            )
        return error(422, "VALIDACION", "Revisa los datos enviados.", detalles)

    @app.exception_handler(HTTPException)
    async def http(_peticion: Request, exc: HTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return error(404, "NO_ENCONTRADO", "No se encontró el recurso.")
        respuesta = error(
            exc.status_code, "SOLICITUD_INVALIDA", "La solicitud no se pudo procesar."
        )
        if exc.headers:
            respuesta.headers.update(exc.headers)
        return respuesta
