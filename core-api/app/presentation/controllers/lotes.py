from uuid import NAMESPACE_URL, UUID, uuid5

from fastapi import APIRouter, Request

from app.domain.entities.desembarque import Especie
from app.domain.entities.lotes import MovimientoInventario, OfertaCatalogo
from app.domain.errores import RangoPrecioInvalido
from app.presentation.controllers.gestion import (
    Busqueda,
    Pagina,
    Pescador,
    Supervisor,
    Tamano,
)
from app.presentation.dependencias import ServiciosAPI, UsuarioActual
from app.presentation.schemas.gestion import PaginaPublica
from app.presentation.schemas.lotes import (
    AjusteInventario,
    CambioEstado,
    CapturaPublica,
    DatosLote,
    Peso,
    Precio,
)

router = APIRouter()


def _correlacion(request: Request) -> UUID:
    valor = request.state.correlacion_id
    try:
        return UUID(valor)
    except ValueError:
        return uuid5(NAMESPACE_URL, valor)


@router.get(
    "/catalogo", tags=["Catálogo"], response_model=PaginaPublica[OfertaCatalogo]
)
def consultar_catalogo(
    _actor: UsuarioActual,
    servicios: ServiciosAPI,
    busqueda: Busqueda = "",
    especie: Busqueda = "",
    precio_minimo: Precio | None = None,
    precio_maximo: Precio | None = None,
    disponible_minimo: Peso | None = None,
    pagina: Pagina = 1,
    tamano: Tamano = 20,
) -> PaginaPublica[OfertaCatalogo]:
    if (
        precio_minimo is not None
        and precio_maximo is not None
        and precio_minimo > precio_maximo
    ):
        raise RangoPrecioInvalido
    return PaginaPublica[OfertaCatalogo].model_validate(
        servicios.lotes.catalogo(
            busqueda.strip(),
            especie.strip(),
            precio_minimo,
            precio_maximo,
            disponible_minimo,
            pagina,
            tamano,
        )
    )


@router.get("/lotes", tags=["Lotes"], response_model=PaginaPublica[CapturaPublica])
def listar_lotes(
    actor: Supervisor,
    servicios: ServiciosAPI,
    embarcacion_id: UUID | None = None,
    pagina: Pagina = 1,
    tamano: Tamano = 20,
) -> PaginaPublica[CapturaPublica]:
    return PaginaPublica[CapturaPublica].model_validate(
        servicios.lotes.listar(actor, embarcacion_id, pagina, tamano)
    )


@router.get("/lotes/especies", tags=["Lotes"], response_model=PaginaPublica[Especie])
def seleccionar_especies(
    _actor: Pescador, servicios: ServiciosAPI, pagina: Pagina = 1, tamano: Tamano = 20
) -> PaginaPublica[Especie]:
    return PaginaPublica[Especie].model_validate(
        servicios.lotes.especies(pagina, tamano)
    )


@router.post("/lotes", tags=["Lotes"], status_code=201)
def registrar(
    datos: DatosLote, actor: Pescador, servicios: ServiciosAPI
) -> CapturaPublica:
    return CapturaPublica.model_validate(
        servicios.lotes.registrar(
            actor,
            datos.desembarque_id,
            datos.especie_id,
            datos.peso_inicial_kg,
            datos.precio_kg,
        )
    )


@router.put("/lotes/{id}/estado", tags=["Lotes"])
def cambiar_estado(
    id: UUID,
    datos: CambioEstado,
    actor: Pescador,
    servicios: ServiciosAPI,
    request: Request,
) -> CapturaPublica:
    return CapturaPublica.model_validate(
        servicios.lotes.cambiar_estado(actor, id, datos.estado, _correlacion(request))
    )


@router.post("/lotes/{id}/ajustes", tags=["Inventario"])
def ajustar(
    id: UUID,
    datos: AjusteInventario,
    actor: Pescador,
    servicios: ServiciosAPI,
    request: Request,
) -> CapturaPublica:
    return CapturaPublica.model_validate(
        servicios.lotes.ajustar(
            actor, id, datos.tipo, datos.cantidad, _correlacion(request)
        )
    )


@router.get(
    "/lotes/{id}/movimientos",
    tags=["Inventario"],
    response_model=PaginaPublica[MovimientoInventario],
)
def movimientos(
    id: UUID,
    actor: Supervisor,
    servicios: ServiciosAPI,
    pagina: Pagina = 1,
    tamano: Tamano = 20,
) -> PaginaPublica[MovimientoInventario]:
    return PaginaPublica[MovimientoInventario].model_validate(
        servicios.lotes.movimientos(actor, id, pagina, tamano)
    )
