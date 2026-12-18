from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from app.application.services.auditoria import ServicioAuditoria
from app.application.services.gestion import actor_vigente
from app.domain.entities.pagos import EstadoPago, MetodoPago, Pago, VistaPago
from app.domain.entities.pedidos import EstadoPedido, Pedido, ResumenPedido
from app.domain.entities.usuario import RolUsuario, Usuario
from app.domain.errores import PedidoInvalido, RecursoInexistente
from app.domain.interfaces.auth import AbrirTransaccion, Transaccion


def _entregado(tx: Transaccion, actor: Usuario, id: UUID, *, bloquear: bool) -> Pedido:
    pedido = tx.pedidos.obtener(id, bloquear=bloquear)
    if pedido is None or (
        (actor.rol == RolUsuario.RESTAURANTE and pedido.comprador_id != actor.id)
        or (actor.rol == RolUsuario.PESCADOR and pedido.pescador_id != actor.id)
    ):
        raise RecursoInexistente
    if pedido.estado != EstadoPedido.ENTREGADO:
        raise PedidoInvalido("El pago solo está disponible para pedidos entregados.")
    return pedido


def _total(tx: Transaccion, pedido: Pedido) -> Decimal:
    total = ResumenPedido(tx.pedidos.detalles(pedido.id), pedido.costo_flete).total
    if total is None or total <= 0:
        raise PedidoInvalido("El pedido no tiene un total acordado válido.")
    return total


def _vista(pago: Pago) -> VistaPago:
    return VistaPago(
        pago.importe, pago.estado, pago.metodo, pago.registrado_en, pago.confirmado_en
    )


class ServicioPagos:
    def __init__(self, transaccion: AbrirTransaccion) -> None:
        self.transaccion = transaccion

    def consultar(self, actor: Usuario, id: UUID) -> VistaPago:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor)
            pedido = _entregado(tx, actual, id, bloquear=False)
            pago = tx.pagos.obtener(id)
            if pago is not None:
                return _vista(pago)
            return VistaPago(_total(tx, pedido), EstadoPago.PENDIENTE)

    def registrar(self, actor: Usuario, id: UUID, metodo: MetodoPago) -> VistaPago:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, (RolUsuario.RESTAURANTE,))
            pedido = _entregado(tx, actual, id, bloquear=True)
            if tx.pagos.obtener(id) is not None:
                raise PedidoInvalido("El pedido ya tiene un pago registrado.")
            pago = Pago(uuid4(), id, _total(tx, pedido), metodo, datetime.now(UTC))
            tx.pagos.insertar(pago)
            ServicioAuditoria.registrar(
                tx.auditoria,
                actual.id,
                "PAGO_REGISTRADO",
                "PAGO",
                pago.id,
                f"Pago declarado para el pedido {id}.",
            )
            return _vista(pago)

    def confirmar(self, actor: Usuario, id: UUID) -> VistaPago:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, (RolUsuario.PESCADOR,))
            _entregado(tx, actual, id, bloquear=True)
            pago = tx.pagos.obtener(id)
            if pago is None:
                raise PedidoInvalido("El restaurante todavía no ha declarado el pago.")
            if pago.confirmado_en is not None:
                raise PedidoInvalido("El pago ya fue confirmado.")
            fecha = datetime.now(UTC)
            tx.pagos.confirmar(pago.id, fecha)
            ServicioAuditoria.registrar(
                tx.auditoria,
                actual.id,
                "PAGO_CONFIRMADO",
                "PAGO",
                pago.id,
                f"Recepción del pago confirmada para el pedido {id}.",
            )
            return _vista(replace(pago, confirmado_en=fecha))
