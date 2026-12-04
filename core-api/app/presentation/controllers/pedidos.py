from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request

from app.domain.entities.logistica import SeguimientoLogistico
from app.domain.entities.pedidos import EstadoPedido, Pedido
from app.domain.entities.usuario import RolUsuario, Usuario
from app.presentation.controllers.gestion import Pagina, Tamano
from app.presentation.controllers.lotes import _correlacion
from app.presentation.dependencias import ServiciosAPI, UsuarioActual, requiere_roles
from app.presentation.schemas.gestion import PaginaPublica
from app.presentation.schemas.pedidos import (
    CambioPedido,
    DatosBorrador,
    OpcionesPedido,
    VistaPublica,
)

router = APIRouter(prefix="/pedidos", tags=["Pedidos"])
Restaurante = Annotated[Usuario, Depends(requiere_roles(RolUsuario.RESTAURANTE))]


@router.get("/opciones")
def opciones(_actor: Restaurante, servicios: ServiciosAPI) -> OpcionesPedido:
    pedidos = servicios.pedidos
    return OpcionesPedido(
        zonas=sorted(pedidos.flete.zonas),
        cortes=sorted(pedidos.corte),
        empaques=sorted(pedidos.empaque),
        hielo=pedidos.hielo is not None,
    )


@router.get("", response_model=PaginaPublica[Pedido])
def listar(
    actor: UsuarioActual,
    servicios: ServiciosAPI,
    estado: EstadoPedido | None = None,
    pagina: Pagina = 1,
    tamano: Tamano = 20,
) -> PaginaPublica[Pedido]:
    return PaginaPublica[Pedido].model_validate(
        servicios.pedidos.listar(actor, estado, pagina, tamano)
    )


@router.post("", status_code=201)
def crear(
    datos: DatosBorrador, actor: Restaurante, servicios: ServiciosAPI
) -> VistaPublica:
    return VistaPublica.model_validate(
        servicios.pedidos.crear(actor, datos.convertir())
    )


@router.get("/{id}")
def consultar(id: UUID, actor: UsuarioActual, servicios: ServiciosAPI) -> VistaPublica:
    return VistaPublica.model_validate(servicios.pedidos.consultar(actor, id))


@router.get("/{id}/seguimiento")
def seguimiento(
    id: UUID, actor: UsuarioActual, servicios: ServiciosAPI
) -> SeguimientoLogistico:
    return servicios.pedidos.seguimiento(actor, id)


@router.put("/{id}/borrador")
def editar(
    id: UUID, datos: DatosBorrador, actor: Restaurante, servicios: ServiciosAPI
) -> VistaPublica:
    return VistaPublica.model_validate(
        servicios.pedidos.editar(actor, id, datos.convertir())
    )


@router.post("/{id}/deshacer")
def deshacer(id: UUID, actor: Restaurante, servicios: ServiciosAPI) -> VistaPublica:
    return VistaPublica.model_validate(servicios.pedidos.deshacer(actor, id))


@router.delete("/{id}", status_code=204)
def eliminar(id: UUID, actor: Restaurante, servicios: ServiciosAPI) -> None:
    servicios.pedidos.eliminar(actor, id)


@router.put("/{id}/estado")
def cambiar(
    id: UUID,
    datos: CambioPedido,
    actor: UsuarioActual,
    servicios: ServiciosAPI,
    request: Request,
) -> VistaPublica:
    return VistaPublica.model_validate(
        servicios.pedidos.cambiar_estado(actor, id, datos.estado, _correlacion(request))
    )
