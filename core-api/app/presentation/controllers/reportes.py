from datetime import date, datetime, time, timedelta
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Query
from pydantic import Field

from app.domain.interfaces.reportes import FiltrosReporte, Reporte, Seccion
from app.presentation.controllers.gestion import Pagina, Tamano
from app.presentation.dependencias import ServiciosAPI, UsuarioActual

router = APIRouter(tags=["Reportes y trazabilidad"])
_LIMA = ZoneInfo("America/Lima")
Fecha = Annotated[date, Field(ge=date(1900, 1, 1), le=date(9998, 12, 31))]


@router.get("/reportes/{seccion}", response_model=Reporte)
def reporte(
    seccion: Seccion,
    actor: UsuarioActual,
    servicios: ServiciosAPI,
    desde: Fecha | None = None,
    hasta: Fecha | None = None,
    especie: UUID | None = None,
    estado: Annotated[str | None, Query(max_length=25)] = None,
    busqueda: Annotated[str, Query(max_length=120, pattern=r"^[^\x00]*$")] = "",
    pagina: Pagina = 1,
    tamano: Tamano = 20,
) -> Reporte:
    filtros = FiltrosReporte(
        datetime.combine(desde, time.min, _LIMA) if desde else None,
        datetime.combine(hasta + timedelta(days=1), time.min, _LIMA) if hasta else None,
        especie,
        estado,
        busqueda.strip(),
        pagina,
        tamano,
    )
    return servicios.reportes.consultar(actor, seccion, filtros)


@router.get("/trazabilidad/lotes/{id}")
def lote(
    id: UUID, actor: UsuarioActual, servicios: ServiciosAPI, pedido: UUID | None = None
) -> dict[str, object]:
    return servicios.reportes.traza_lote(actor, id, pedido)


@router.get("/trazabilidad/pedidos/{id}")
def pedido(
    id: UUID, actor: UsuarioActual, servicios: ServiciosAPI
) -> dict[str, object]:
    return servicios.reportes.traza_pedido(actor, id)
