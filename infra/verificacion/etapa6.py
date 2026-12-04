"""Ejecutar únicamente sobre el proyecto aislado pesca-etapa6-verificacion."""

import json
import os
import subprocess
import time
from datetime import UTC, datetime
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

BASE = "http://localhost:18086"
CORE = "/api/v1"
NOTIF = "/api/notificaciones/v1"
DC = [
    "docker", "compose", "--env-file", ".env.verificacion-etapa6",
    "-p", "pesca-etapa6-verificacion", "-f", "compose.yaml", "-f", "compose.test.yaml",
]
CLAVE = "Pruebas locales aisladas 123"
PUBLICAR = """
import asyncio, os, sys, aio_pika
from topologia import declarar
async def main():
    async with await aio_pika.connect(host='rabbitmq', login=os.environ['RABBITMQ_DEFAULT_USER'], password=os.environ['RABBITMQ_DEFAULT_PASS']) as conexion:
        canal = await conexion.channel(publisher_confirms=True, on_return_raises=True)
        eventos, _ = await declarar(canal)
        await eventos.publish(aio_pika.Message(sys.stdin.buffer.read(), delivery_mode=aio_pika.DeliveryMode.PERSISTENT),
                              routing_key='lote.publicado', mandatory=True, timeout=4)
asyncio.run(main())
"""
ESTADO_OUTBOX = """
import os, sys
import psycopg
with psycopg.connect(host='postgres', dbname='pesca_core', user=os.environ['RELAY_DB_USER'], password=os.environ['RELAY_DB_PASSWORD']) as c:
    for fila in c.execute("SELECT contenido, publicado, intentos FROM registros_outbox WHERE contenido->'datos'->>'lote_id'=%s", (sys.argv[1],)):
        import json
        print(json.dumps(fila))
"""
PERMISOS = """
import os, psycopg
from psycopg.errors import InsufficientPrivilege
with psycopg.connect(host='postgres', dbname='pesca_core', user=os.environ['RELAY_DB_USER'], password=os.environ['RELAY_DB_PASSWORD'], autocommit=True) as c:
    assert c.execute("SELECT has_column_privilege(current_user, 'registros_outbox', 'publicado', 'UPDATE')").fetchone()[0]
    for sql in ("SELECT id FROM usuarios LIMIT 1", "UPDATE registros_outbox SET contenido='{}' WHERE false", "DELETE FROM registros_outbox WHERE false"):
        try:
            c.execute(sql)
        except InsufficientPrivilege:
            continue
        raise AssertionError("Permiso indebido del relay")
"""


def compose(*args: str, entrada: str | None = None) -> str:
    salida = subprocess.run([*DC, *args], input=entrada, capture_output=True, encoding="utf-8")
    if salida.returncode:
        raise RuntimeError(f"Falló compose {' '.join(args[:3])}: {salida.stderr}")
    return salida.stdout


def api(metodo: str, ruta: str, estado: int, token: str | None = None, datos: object = None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = Request(BASE + ruta, json.dumps(datos).encode() if datos is not None else None,
                  headers=headers, method=metodo)
    try:
        respuesta = urlopen(req, timeout=8)
    except HTTPError as error:
        respuesta = error
    with respuesta:
        cuerpo = respuesta.read()
        assert respuesta.status == estado, (metodo, ruta, respuesta.status, cuerpo[:300])
        return json.loads(cuerpo) if cuerpo and "json" in respuesta.headers.get("Content-Type", "") else None


def esperar(condicion, descripcion: str, limite: int = 35):
    hasta = time.monotonic() + limite
    while time.monotonic() < hasta:
        valor = condicion()
        if valor:
            return valor
        time.sleep(.6)
    raise AssertionError(descripcion)


def crear_usuario(rol: str) -> str:
    correo = f"{uuid4().hex}@example.org"
    api("POST", CORE + "/auth/registro", 201, datos={
        "nombre": "Cuenta aislada", "correo": correo, "rol": rol, "contrasena": CLAVE,
    })
    return api("POST", CORE + "/auth/login", 200, datos={"correo": correo, "contrasena": CLAVE})["access_token"]


def lista(actor: str) -> list[dict]:
    return api("GET", NOTIF + "/notificaciones", 200, actor)["items"]


def pendientes(actor: str) -> int:
    return api("GET", NOTIF + "/notificaciones/contador", 200, actor)["pendientes"]


def lote_publicado(vendedor: str, turno: str, especie: str) -> str:
    lote = api("POST", CORE + "/lotes", 201, vendedor, {
        "desembarque_id": turno, "especie_id": especie, "peso_inicial_kg": "10", "precio_kg": "15",
    })["lote"]["id"]
    api("PUT", CORE + f"/lotes/{lote}/estado", 200, vendedor, {"estado": "PUBLICADO"})
    return lote


def estado_outbox(lote: str):
    filas = compose("exec", "-T", "outbox-relay", "python", "-c", ESTADO_OUTBOX, lote).splitlines()
    return [json.loads(fila) for fila in filas]


def publicar(evento: object) -> None:
    compose("exec", "-T", "notifications", "python", "-c", PUBLICAR, entrada=json.dumps(evento))


def ddl_notificaciones(tabla: str, nuevo: str) -> None:
    assert (tabla, nuevo) in {("notificaciones", "notificaciones_simulacion"), ("notificaciones_simulacion", "notificaciones")}
    compose("exec", "-T", "postgres", "sh", "-c",
            'exec psql -Xq -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d pesca_notifications',
            entrada=f"ALTER TABLE {tabla} RENAME TO {nuevo};\n")


def principal() -> None:
    api("GET", CORE + "/salud", 200)
    api("GET", NOTIF + "/salud", 200)
    api("POST", "/internal/v1/sesiones/validar", 404)
    api("POST", NOTIF + "/internal/v1/sesiones/validar", 404)
    assert "/internal/v1/sesiones/validar" not in api("GET", CORE + "/openapi.json", 200)["paths"]
    compose("exec", "-T", "outbox-relay", "python", "-c", PERMISOS)
    admin = api("POST", CORE + "/auth/login", 200, datos={
        "correo": os.environ["ADMIN_INICIAL_CORREO"], "contrasena": os.environ["ADMIN_INICIAL_CLAVE"],
    })["access_token"]
    comprador, ajeno, vendedor = (crear_usuario(rol) for rol in ("RESTAURANTE", "RESTAURANTE", "PESCADOR"))
    barco = api("POST", CORE + "/embarcaciones", 201, vendedor, {"nombre": "QA", "matricula": uuid4().hex})["id"]
    turno = api("POST", CORE + "/turnos-desembarque", 201, vendedor, {"embarcacion_id": barco})["id"]
    for estado in ("ATRACADA", "DESEMBARCANDO", "DESEMBARQUE_FINALIZADO"):
        api("PUT", CORE + f"/turnos-desembarque/{turno}/estado", 200, admin, {"estado": estado})
    especie = api("POST", CORE + "/especies", 201, admin, {
        "nombre": "Caballa QA " + uuid4().hex, "categoria": "Prueba aislada", "activa": True,
    })["id"]
    ruta = NOTIF + "/suscripciones/" + especie
    api("PUT", ruta, 403, vendedor)
    api("PUT", NOTIF + "/suscripciones/" + str(uuid4()), 404, comprador)
    api("PUT", ruta, 204, comprador)
    api("PUT", ruta, 204, comprador)
    api("PUT", ruta, 204, ajeno)
    api("DELETE", ruta, 204, ajeno)
    assert api("GET", NOTIF + "/suscripciones", 200, comprador)["total"] == 1
    assert api("GET", NOTIF + "/especies", 200, comprador)["items"]

    compose("stop", "notifications")
    try:
        lote = lote_publicado(vendedor, turno, especie)
        pedido = api("POST", CORE + "/pedidos", 201, comprador, {
            "destino": "Ubicación QA", "zona": "Zona QA", "detalles": [
                {"lote_id": lote, "cantidad_kg": "1", "tipo_corte": "Entero", "tipo_empaque": "Caja"},
            ],
        })["pedido"]["id"]
        api("PUT", CORE + f"/pedidos/{pedido}/estado", 200, comprador, {"estado": "PENDIENTE"})
        api("PUT", CORE + f"/pedidos/{pedido}/estado", 200, vendedor, {"estado": "CONFIRMADO"})
        evento = esperar(lambda: next((v[0] for v in estado_outbox(lote) if v[1]), None),
                         "El relay no confirmó mientras notifications estaba detenido.")
    finally:
        compose("up", "-d", "--wait", "--no-deps", "notifications")
    esperar(lambda: pendientes(comprador) == 2 and pendientes(vendedor) == 1, "La cola no se recuperó.")
    assert pendientes(ajeno) == 0
    ofertas = [n for n in lista(comprador) if n["titulo"] == "Nueva oferta pesquera"]
    assert len(ofertas) == 1
    lectura = NOTIF + f"/notificaciones/{ofertas[0]['id']}/lectura"
    api("PUT", lectura, 404, ajeno)
    api("PUT", lectura, 204, comprador)
    assert pendientes(comprador) == 1
    publicar(evento)
    publicar(evento)
    time.sleep(2)
    assert len(lista(comprador)) == 2 and pendientes(comprador) == 1
    print("RabbitMQ real: operación comercial con notifications detenido, acumulación, recuperación y duplicados.")

    anterior = compose("logs", "--no-color", "notifications").count("procesamiento_reprogramado")
    prueba = {**evento, "evento_id": str(uuid4()), "ocurrido_en": datetime.now(UTC).isoformat()}
    ddl_notificaciones("notificaciones", "notificaciones_simulacion")
    try:
        publicar(prueba)
        esperar(lambda: compose("logs", "--no-color", "notifications").count("procesamiento_reprogramado") > anterior,
                 "El consumidor no reprogramó el evento transitorio.")
    finally:
        ddl_notificaciones("notificaciones_simulacion", "notificaciones")
    esperar(lambda: pendientes(comprador) == 2, "El evento reintentado no llegó.")
    publicar({"tipo": "lote.publicado", "version": 1})
    esperar(lambda: any(linea.split()[:1] == ["pdp.notificaciones.fallidos"] and linea.split()[1] != "0"
                        for linea in compose("exec", "-T", "rabbitmq", "rabbitmqctl", "-q", "list_queues", "name", "messages_ready").splitlines()),
             "El mensaje inválido no llegó a la DLQ.")
    print("RabbitMQ real: reintento ante fallo PostgreSQL y mensaje inválido en la DLQ.")

    compose("stop", "rabbitmq")
    try:
        pendiente = lote_publicado(vendedor, turno, especie)
        esperar(lambda: any(not v[1] and v[2] >= 1 for v in estado_outbox(pendiente)),
                 "El evento no permaneció pendiente durante la caída.")
    finally:
        compose("up", "-d", "--wait", "rabbitmq")
    esperar(lambda: any(v[1] for v in estado_outbox(pendiente)), "No se recuperó la publicación.")
    esperar(lambda: pendientes(comprador) == 3, "No se recuperó el consumidor tras la caída.")
    print("Outbox: evento conservado sin RabbitMQ y entregado al restablecer el intermediario.")

    api("POST", CORE + "/auth/logout", 204, ajeno)
    api("GET", NOTIF + "/notificaciones/contador", 401, ajeno)
    compose("stop", "core-api")
    try:
        api("GET", NOTIF + "/notificaciones/contador", 503, comprador)
    finally:
        compose("up", "-d", "--wait", "--no-deps", "core-api")
    assert pendientes(comprador) == 3
    print("AMP-07: permisos, propiedad, revocación inmediata, rutas privadas y fallo cerrado verificados.")


if __name__ == "__main__":
    principal()
