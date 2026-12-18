from uuid import UUID

from fastapi import APIRouter

from app.domain.entities.pagos import VistaPago
from app.presentation.dependencias import ServiciosAPI, UsuarioActual
from app.presentation.schemas.pagos import DeclaracionPago

router = APIRouter(prefix="/pedidos", tags=["Pagos manuales"])


@router.get("/{id}/pago")
def consultar(id: UUID, actor: UsuarioActual, servicios: ServiciosAPI) -> VistaPago:
    return servicios.pagos.consultar(actor, id)


@router.post("/{id}/pago", status_code=201)
def registrar(
    id: UUID, datos: DeclaracionPago, actor: UsuarioActual, servicios: ServiciosAPI
) -> VistaPago:
    return servicios.pagos.registrar(actor, id, datos.metodo)


@router.post("/{id}/pago/confirmar")
def confirmar(id: UUID, actor: UsuarioActual, servicios: ServiciosAPI) -> VistaPago:
    return servicios.pagos.confirmar(actor, id)
