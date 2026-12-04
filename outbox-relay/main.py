import asyncio
import json
import logging
import os
from enum import Enum

import aio_pika
import psycopg
from aio_pika.abc import AbstractConnection, AbstractExchange
from pamqp import commands
from psycopg import AsyncConnection

from topologia import declarar

log = logging.getLogger("outbox-relay")


class Resultado(Enum):
    VACIO = "sin_eventos"
    PUBLICADO = "publicado"
    REINTENTAR = "reintentar"


class Relay:
    def __init__(self) -> None:
        self.conexion: AbstractConnection | None = None
        self.eventos: AbstractExchange | None = None

    async def conectar(self) -> AbstractExchange:
        if self.eventos is not None and self.conexion is not None and not self.conexion.is_closed:
            return self.eventos
        self.conexion = await aio_pika.connect(
            host="rabbitmq", login=os.environ["RABBITMQ_DEFAULT_USER"],
            password=os.environ["RABBITMQ_DEFAULT_PASS"], timeout=5, heartbeat=30,
        )
        canal = await self.conexion.channel(publisher_confirms=True, on_return_raises=True)
        self.eventos, _ = await declarar(canal)
        return self.eventos

    async def cerrar(self) -> None:
        self.eventos = None
        if self.conexion is not None and not self.conexion.is_closed:
            await self.conexion.close()
        self.conexion = None

    async def procesar(self, bd: AsyncConnection) -> Resultado:
        async with bd.transaction():
            fila = await (
                await bd.execute(
                    "SELECT id, contenido FROM registros_outbox WHERE NOT publicado "
                    "ORDER BY intentos, id LIMIT 1 FOR UPDATE SKIP LOCKED"
                )
            ).fetchone()
            if fila is None:
                return Resultado.VACIO
            id, evento = fila
            try:
                destino = await self.conectar()
                confirmacion = await destino.publish(
                    aio_pika.Message(
                        json.dumps(evento).encode(), content_type="application/json",
                        delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                        message_id=evento["evento_id"], correlation_id=evento["correlacion_id"],
                    ),
                    routing_key=evento["tipo"], mandatory=True, timeout=5,
                )
                if not isinstance(confirmacion, commands.Basic.Ack):
                    raise RuntimeError("RabbitMQ no confirmó la publicación.")
            except Exception:
                await bd.execute("UPDATE registros_outbox SET intentos=intentos+1 WHERE id=%s", (id,))
                await self.cerrar()
                return Resultado.REINTENTAR
            await bd.execute("UPDATE registros_outbox SET publicado=true WHERE id=%s", (id,))
            return Resultado.PUBLICADO


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    relay = Relay()
    pausa = 1
    try:
        while True:
            try:
                async with await psycopg.AsyncConnection.connect(
                    host="postgres", dbname="pesca_core", user=os.environ["RELAY_DB_USER"],
                    password=os.environ["RELAY_DB_PASSWORD"], connect_timeout=5, autocommit=True,
                ) as bd:
                    while True:
                        resultado = await relay.procesar(bd)
                        if resultado == Resultado.REINTENTAR:
                            log.warning('{"servicio":"outbox-relay","estado":"reintento"}')
                            await asyncio.sleep(pausa)
                            pausa = min(pausa * 2, 30)
                        else:
                            pausa = 1
                            if resultado == Resultado.VACIO:
                                await asyncio.sleep(1)
            except (OSError, psycopg.Error):
                log.warning('{"servicio":"outbox-relay","estado":"postgres_no_disponible"}')
                await asyncio.sleep(pausa)
                pausa = min(pausa * 2, 30)
    finally:
        await relay.cerrar()


if __name__ == "__main__":
    asyncio.run(main())
