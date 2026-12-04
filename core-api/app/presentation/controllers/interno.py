from hmac import compare_digest
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Request

from app.domain.entities.desembarque import Especie
from app.domain.errores import RecursoInexistente
from app.presentation.controllers.gestion import Busqueda, Pagina, Tamano
from app.presentation.dependencias import ServiciosAPI, UsuarioActual
from app.presentation.schemas.gestion import PaginaPublica

router = APIRouter(prefix="/internal/v1", include_in_schema=False)


def requiere_servicio(
    request: Request,
    clave: Annotated[str | None, Header(alias="X-Servicio-Clave")] = None,
) -> None:
    secreto = request.app.state.config.internal_auth_secret
    if secreto is None:
        raise HTTPException(status_code=503)
    if clave is None or not compare_digest(
        clave.encode(), secreto.get_secret_value().encode()
    ):
        raise HTTPException(status_code=401, headers={"X-Servicio-Rechazado": "1"})


@router.post("/sesiones/validar", dependencies=[Depends(requiere_servicio)])
def validar_sesion(actor: UsuarioActual) -> dict[str, str]:
    return {"usuario_id": str(actor.id), "rol": actor.rol.value}


@router.get(
    "/especies",
    dependencies=[Depends(requiere_servicio)],
    response_model=PaginaPublica[Especie],
)
def listar_especies(
    servicios: ServiciosAPI,
    pagina: Pagina = 1,
    tamano: Tamano = 20,
    busqueda: Busqueda = "",
) -> PaginaPublica[Especie]:
    return PaginaPublica[Especie].model_validate(
        servicios.especies.listar(busqueda.strip(), True, pagina, tamano)
    )


@router.post("/especies/nombres", dependencies=[Depends(requiere_servicio)])
def nombres_especies(
    ids: Annotated[list[UUID], Body(max_length=100)], servicios: ServiciosAPI
) -> dict[str, str]:
    with servicios.especies.transaccion() as tx:
        return {
            str(id): especie.nombre
            for id in ids
            if (especie := tx.especies.obtener(id)) is not None
        }


@router.get("/especies/{id}", dependencies=[Depends(requiere_servicio)])
def obtener_especie(id: UUID, servicios: ServiciosAPI) -> Especie:
    with servicios.especies.transaccion() as tx:
        especie = tx.especies.obtener(id)
    if especie is None or not especie.activa:
        raise RecursoInexistente
    return especie
