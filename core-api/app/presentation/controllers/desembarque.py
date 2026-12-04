from typing import Literal
from uuid import UUID

from fastapi import APIRouter

from app.domain.entities.desembarque import (
    Especie,
    RestriccionEspecie,
    TurnoDesembarque,
)
from app.presentation.controllers.gestion import (
    Administrador,
    Busqueda,
    Pagina,
    Pescador,
    Supervisor,
    Tamano,
)
from app.presentation.dependencias import ServiciosAPI
from app.presentation.schemas.desembarque import (
    DatosEspecie,
    Periodo,
    Solicitud,
    Transicion,
)
from app.presentation.schemas.gestion import PaginaPublica

router = APIRouter()
Vista = Literal["cola", "activos", "historial", "completados"]


@router.get(
    "/turnos-desembarque",
    tags=["Desembarque"],
    response_model=PaginaPublica[TurnoDesembarque],
)
def listar_turnos(
    actor: Supervisor,
    servicios: ServiciosAPI,
    vista: Vista = "cola",
    pagina: Pagina = 1,
    tamano: Tamano = 20,
) -> PaginaPublica[TurnoDesembarque]:
    return PaginaPublica[TurnoDesembarque].model_validate(
        servicios.desembarque.listar(actor, vista, pagina, tamano)
    )


@router.post("/turnos-desembarque", tags=["Desembarque"], status_code=201)
def solicitar(
    datos: Solicitud, actor: Pescador, servicios: ServiciosAPI
) -> TurnoDesembarque:
    return servicios.desembarque.solicitar(actor, datos.embarcacion_id)


@router.put("/turnos-desembarque/{id}/estado", tags=["Desembarque"])
def avanzar(
    id: UUID, datos: Transicion, actor: Administrador, servicios: ServiciosAPI
) -> TurnoDesembarque:
    return servicios.desembarque.avanzar(actor, id, datos.estado)


@router.get("/especies", tags=["Especies"], response_model=PaginaPublica[Especie])
def listar_especies(
    _actor: Administrador,
    servicios: ServiciosAPI,
    busqueda: Busqueda = "",
    activa: bool | None = None,
    pagina: Pagina = 1,
    tamano: Tamano = 20,
) -> PaginaPublica[Especie]:
    return PaginaPublica[Especie].model_validate(
        servicios.especies.listar(busqueda.strip(), activa, pagina, tamano)
    )


@router.post("/especies", tags=["Especies"], status_code=201)
def crear_especie(
    datos: DatosEspecie, actor: Administrador, servicios: ServiciosAPI
) -> Especie:
    return servicios.especies.guardar(
        actor, datos.nombre, datos.categoria, datos.activa
    )


@router.put("/especies/{id}", tags=["Especies"])
def editar_especie(
    id: UUID, datos: DatosEspecie, actor: Administrador, servicios: ServiciosAPI
) -> Especie:
    return servicios.especies.guardar(
        actor, datos.nombre, datos.categoria, datos.activa, id
    )


@router.get(
    "/especies/{id}/restricciones",
    tags=["Especies"],
    response_model=PaginaPublica[RestriccionEspecie],
)
def listar_restricciones(
    id: UUID,
    _actor: Administrador,
    servicios: ServiciosAPI,
    vigente: bool | None = None,
    pagina: Pagina = 1,
    tamano: Tamano = 20,
) -> PaginaPublica[RestriccionEspecie]:
    return PaginaPublica[RestriccionEspecie].model_validate(
        servicios.especies.listar_restricciones(id, vigente, pagina, tamano)
    )


@router.post("/especies/{id}/restricciones", tags=["Especies"], status_code=201)
def crear_restriccion(
    id: UUID, datos: Periodo, actor: Administrador, servicios: ServiciosAPI
) -> RestriccionEspecie:
    return servicios.especies.guardar_restriccion(
        actor, id, datos.fecha_inicio, datos.fecha_fin, datos.motivo
    )


@router.put("/especies/{id}/restricciones/{restriccion_id}", tags=["Especies"])
def editar_restriccion(
    id: UUID,
    restriccion_id: UUID,
    datos: Periodo,
    actor: Administrador,
    servicios: ServiciosAPI,
) -> RestriccionEspecie:
    return servicios.especies.guardar_restriccion(
        actor, id, datos.fecha_inicio, datos.fecha_fin, datos.motivo, restriccion_id
    )
