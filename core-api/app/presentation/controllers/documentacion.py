from html import escape

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

router = APIRouter()


@router.get("/docs", include_in_schema=False)
def documentacion(peticion: Request) -> HTMLResponse:
    esquema = peticion.app.openapi()
    operaciones = []
    for ruta, metodos in esquema["paths"].items():
        for metodo, operacion in metodos.items():
            operaciones.append(
                f"<li><strong>{escape(operacion['summary'])}</strong> "
                f"<code>{escape(metodo.upper())} {escape(ruta)}</code></li>"
            )
    return HTMLResponse(
        '<!doctype html><html lang="es-PE"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>API de Pesca Directa Pucusana</title>"
        "<main><h1>API de Pesca Directa Pucusana</h1>"
        '<p><a href="openapi.json">Contrato OpenAPI (JSON)</a></p>'
        "<h2>Operaciones</h2><ul>" + "".join(operaciones) + "</ul></main></html>"
    )
