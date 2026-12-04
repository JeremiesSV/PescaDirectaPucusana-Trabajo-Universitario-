from dataclasses import dataclass

from app.domain.entities.pedidos import EstadoPedido as E
from app.domain.errores import TransicionInvalida


@dataclass(frozen=True)
class EstadoPedidoOperativo:
    destinos: frozenset[E]

    def avanzar(self, destino: E) -> E:
        if destino not in self.destinos:
            raise TransicionInvalida
        return destino


ESTADOS_PEDIDO = {
    E.BORRADOR: EstadoPedidoOperativo(frozenset({E.PENDIENTE})),
    E.PENDIENTE: EstadoPedidoOperativo(
        frozenset({E.CONFIRMADO, E.RECHAZADO, E.CANCELADO})
    ),
    E.CONFIRMADO: EstadoPedidoOperativo(frozenset({E.EN_PREPARACION, E.CANCELADO})),
    E.EN_PREPARACION: EstadoPedidoOperativo(frozenset({E.EN_TRANSITO, E.CANCELADO})),
    E.EN_TRANSITO: EstadoPedidoOperativo(frozenset({E.ENTREGADO})),
    E.ENTREGADO: EstadoPedidoOperativo(frozenset()),
    E.RECHAZADO: EstadoPedidoOperativo(frozenset()),
    E.CANCELADO: EstadoPedidoOperativo(frozenset()),
}
