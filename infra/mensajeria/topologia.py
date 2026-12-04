from aio_pika import ExchangeType
from aio_pika.abc import AbstractChannel, AbstractExchange, AbstractQueue

EVENTOS = "pdp.eventos"
COLA = "pdp.notificaciones"
DLQ = "pdp.notificaciones.fallidos"
REINTENTOS = (1000, 5000, 15000)


async def declarar(canal: AbstractChannel) -> tuple[AbstractExchange, AbstractQueue]:
    eventos = await canal.declare_exchange(EVENTOS, ExchangeType.TOPIC, durable=True)
    cola = await canal.declare_queue(COLA, durable=True)
    for clave in ("lote.publicado", "pedido.estado_actualizado"):
        await cola.bind(eventos, routing_key=clave)
    await canal.declare_queue(DLQ, durable=True)
    for i, demora in enumerate(REINTENTOS, start=1):
        await canal.declare_queue(
            f"{COLA}.reintento.{i}", durable=True,
            arguments={"x-message-ttl": demora, "x-dead-letter-exchange": "",
                       "x-dead-letter-routing-key": COLA},
        )
    return eventos, cola
