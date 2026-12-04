import asyncio
import logging
import os
from typing import Annotated, Literal
from uuid import UUID

import aio_pika
from aio_pika.abc import AbstractChannel, AbstractIncomingMessage, AbstractRobustConnection
from pamqp import commands
from pydantic import AwareDatetime, BaseModel, Field, TypeAdapter, ValidationError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from topologia import COLA, DLQ, REINTENTOS, declarar

log = logging.getLogger("notifications")
ESTADOS = {
    "PENDIENTE": "pendiente de confirmación", "CONFIRMADO": "confirmado",
    "RECHAZADO": "rechazado", "CANCELADO": "cancelado",
    "EN_PREPARACION": "en preparación", "EN_TRANSITO": "en tránsito", "ENTREGADO": "entregado",
}


class Sobre(BaseModel):
    evento_id: UUID
    version: Literal[1]
    ocurrido_en: AwareDatetime
    correlacion_id: UUID


class DatosOferta(BaseModel):
    lote_id: UUID
    especie_id: UUID


class DatosPedido(BaseModel):
    pedido_id: UUID
    comprador_id: UUID
    pescador_id: UUID
    estado: Literal["PENDIENTE", "CONFIRMADO", "RECHAZADO", "CANCELADO", "EN_PREPARACION", "EN_TRANSITO", "ENTREGADO"]


class Oferta(Sobre):
    tipo: Literal["lote.publicado"]
    datos: DatosOferta


class Pedido(Sobre):
    tipo: Literal["pedido.estado_actualizado"]
    datos: DatosPedido


Evento = Annotated[Oferta | Pedido, Field(discriminator="tipo")]
_ESQUEMA = TypeAdapter[Evento](Evento)


async def procesar(bd: AsyncEngine, evento: Evento) -> None:
    async with bd.begin() as cn:
        registrado = await cn.scalar(text(
            "INSERT INTO eventos_procesados(evento_id) VALUES (:id) "
            "ON CONFLICT DO NOTHING RETURNING evento_id"
        ), {"id": evento.evento_id})
        if registrado is None:
            return
        if isinstance(evento, Oferta):
            await cn.execute(text(
                "INSERT INTO notificaciones (id, usuario_id, evento_id, titulo, mensaje, fecha) "
                "SELECT gen_random_uuid(), usuario_id, :id, 'Nueva oferta pesquera', "
                "'Se publicó un lote de una especie a la que estás suscrito. Consúltalo en el catálogo.', :fecha "
                "FROM suscripciones WHERE especie_id=:especie AND activa"
            ), {"id": evento.evento_id, "fecha": evento.ocurrido_en, "especie": evento.datos.especie_id})
        else:
            datos = evento.datos
            usuarios = {datos.comprador_id, datos.pescador_id} if datos.estado in {"EN_TRANSITO", "ENTREGADO"} else {
                datos.pescador_id if datos.estado in {"PENDIENTE", "CANCELADO"} else datos.comprador_id
            }
            await cn.execute(text(
                "INSERT INTO notificaciones (id, usuario_id, evento_id, titulo, mensaje, fecha) "
                "VALUES (gen_random_uuid(), :usuario, :id, 'Actualización de pedido', :mensaje, :fecha)"
            ), [{"usuario": usuario, "id": evento.evento_id, "fecha": evento.ocurrido_en,
                "mensaje": f"El pedido {datos.pedido_id} está {ESTADOS[datos.estado]}."}
                for usuario in usuarios])


class Consumidor:
    def __init__(self, bd: AsyncEngine) -> None:
        self.bd = bd
        self.conexion: AbstractRobustConnection | None = None

    @property
    def disponible(self) -> bool:
        return bool(self.conexion is not None and self.conexion.connected.is_set())

    async def _trasladar(self, canal: AbstractChannel, mensaje: AbstractIncomingMessage,
                        destino: str, intento: int) -> None:
        confirmado = await canal.default_exchange.publish(
            aio_pika.Message(mensaje.body, content_type="application/json",
                             delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                             message_id=mensaje.message_id, correlation_id=mensaje.correlation_id,
                             headers={"intento": intento}),
            routing_key=destino, mandatory=True, timeout=5,
        )
        if not isinstance(confirmado, commands.Basic.Ack):
            raise RuntimeError("RabbitMQ no confirmó el traslado.")

    async def recibir(self, canal: AbstractChannel, mensaje: AbstractIncomingMessage) -> None:
        intento = mensaje.headers.get("intento", 0)
        intento = intento if isinstance(intento, int) and 0 <= intento <= len(REINTENTOS) else len(REINTENTOS)
        try:
            try:
                evento = _ESQUEMA.validate_json(mensaje.body)
            except ValidationError:
                await self._trasladar(canal, mensaje, DLQ, intento)
                log.warning('{"servicio":"notifications","estado":"evento_invalido"}')
            else:
                try:
                    await procesar(self.bd, evento)
                except Exception:
                    destino = f"{COLA}.reintento.{intento + 1}" if intento < len(REINTENTOS) else DLQ
                    await self._trasladar(canal, mensaje, destino, min(intento + 1, len(REINTENTOS)))
                    log.warning('{"servicio":"notifications","estado":"procesamiento_reprogramado"}')
            await mensaje.ack()
        except Exception:
            # Si el traslado falla, la copia original permanece disponible.
            await asyncio.sleep(1)
            if not mensaje.processed:
                await mensaje.nack(requeue=True)

    async def iniciar(self) -> None:
        while True:
            conexion = None
            try:
                conexion = await aio_pika.connect_robust(
                    host="rabbitmq", login=os.environ["RABBITMQ_DEFAULT_USER"],
                    password=os.environ["RABBITMQ_DEFAULT_PASS"], timeout=5, heartbeat=30,
                )
                canal = await conexion.channel(publisher_confirms=True, on_return_raises=True)
                await canal.set_qos(prefetch_count=12)
                _, cola = await declarar(canal)

                async def recibir(mensaje: AbstractIncomingMessage) -> None:
                    await self.recibir(canal, mensaje)

                await cola.consume(recibir, no_ack=False)
                self.conexion = conexion
                await asyncio.shield(conexion.closed())
                self.conexion = None
            except asyncio.CancelledError:
                raise
            except Exception:
                log.warning('{"servicio":"notifications","estado":"rabbitmq_no_disponible"}')
            finally:
                self.conexion = None
                if conexion is not None and not conexion.is_closed:
                    await conexion.close()
            await asyncio.sleep(2)
