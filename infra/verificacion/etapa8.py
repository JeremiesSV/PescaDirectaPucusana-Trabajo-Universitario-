"""Datos ficticios y verificación exclusiva de proyectos Compose aislados."""

import argparse
import json
import math
import os
import secrets
import subprocess
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

import etapa6 as prueba

C = prueba.CORE
N = prueba.NOTIF
ADMIN = "admin-demo@example.org"
PESCADOR = "pescador-demo@example.org"
RESTAURANTE = "restaurante-demo@example.org"
PROYECTOS = {
    "pesca-demostracion": (".env.demostracion", "18088"),
    "pesca-etapa8-verificacion": (".env.verificacion-etapa8", "18089"),
}


def configurar() -> bool:
    proyecto = os.environ.get("PDP_DEMO_PROYECTO", "")
    if proyecto not in PROYECTOS:
        raise SystemExit(
            "Usa infra/verificacion/etapa8.py para iniciar un entorno aislado."
        )
    archivo, puerto = PROYECTOS[proyecto]
    if (os.environ.get("PDP_DEMO_ARCHIVO"), os.environ.get("WEB_PORT")) != (
        archivo,
        puerto,
    ):
        raise SystemExit("Configuración aislada inválida.")
    prueba.BASE = f"http://127.0.0.1:{puerto}"
    prueba.DC = [
        "docker",
        "compose",
        "--env-file",
        archivo,
        "-p",
        proyecto,
        "-f",
        "compose.yaml",
        "-f",
        "compose.test.yaml",
        "-f",
        "compose.demo.yaml",
    ]
    publicados = prueba.compose("port", "web", "80").strip()
    assert publicados == f"127.0.0.1:{puerto}", (
        "El entorno debe estar enlazado solo a localhost."
    )
    return proyecto == "pesca-etapa8-verificacion"


def iniciar(correo: str, rol: str | None = None) -> str:
    clave = os.environ["ADMIN_INICIAL_CLAVE"]
    if rol:
        req = Request(
            prueba.BASE + C + "/auth/registro",
            method="POST",
            data=json.dumps(
                {
                    "nombre": f"Datos de demostración · {rol.title()}",
                    "correo": correo,
                    "contrasena": clave,
                    "rol": rol,
                }
            ).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(req, timeout=10) as respuesta:
                assert respuesta.status == 201
        except HTTPError as error:
            if error.code != 409:
                raise
    return prueba.api(
        "POST", C + "/auth/login", 200, datos={"correo": correo, "contrasena": clave}
    )["access_token"]


def cargar(admin: str, vendedor: str, comprador: str) -> str:
    venta = prueba.api("GET", C + "/reportes/ventas", 200, comprador)
    if venta["items"]:
        return venta["items"][0]["id"]
    api = prueba.api
    sufijo = uuid4().hex[:8].upper()
    barco = api(
        "POST",
        C + "/embarcaciones",
        201,
        vendedor,
        {"nombre": "Lancha de demostración", "matricula": "DEMO-" + sufijo},
    )["id"]
    turno = api(
        "POST", C + "/turnos-desembarque", 201, vendedor, {"embarcacion_id": barco}
    )["id"]
    for estado in ("ATRACADA", "DESEMBARCANDO", "DESEMBARQUE_FINALIZADO", "DESPACHADA"):
        api(
            "PUT",
            C + f"/turnos-desembarque/{turno}/estado",
            200,
            admin,
            {"estado": estado},
        )
    lotes = []
    for especie in ("Caballa", "Bonito"):
        id = api(
            "POST",
            C + "/especies",
            201,
            admin,
            {
                "nombre": f"{especie} · Demostración {sufijo}",
                "categoria": "Datos de demostración",
                "activa": True,
            },
        )["id"]
        api("PUT", N + f"/suscripciones/{id}", 204, comprador)
        lotes.append(prueba.lote_publicado(vendedor, turno, id))
    pedido = api(
        "POST",
        C + "/pedidos",
        201,
        comprador,
        {
            "destino": "Restaurante de demostración",
            "zona": "Lima Sur",
            "detalles": [
                {
                    "lote_id": lotes[0],
                    "cantidad_kg": "3",
                    "tipo_corte": "Entero",
                    "tipo_empaque": "Caja",
                }
            ],
        },
    )["pedido"]["id"]
    for estado, actor in (
        ("PENDIENTE", comprador),
        ("CONFIRMADO", vendedor),
        ("EN_PREPARACION", vendedor),
        ("EN_TRANSITO", admin),
        ("ENTREGADO", admin),
    ):
        api("PUT", C + f"/pedidos/{pedido}/estado", 200, actor, {"estado": estado})
    prueba.esperar(
        lambda: any("entregado" in n["mensaje"] for n in prueba.lista(comprador)),
        "Falta el aviso.",
    )
    return pedido


_ACL = """
psql -v ON_ERROR_STOP=1 -qAt -U "$POSTGRES_USER" -d postgres -v core="$CORE_DB_USER" -v notif="$NOTIF_DB_USER" -v relay="$RELAY_DB_USER" <<'SQL'
SELECT has_database_privilege(:'core','pesca_notifications','CONNECT'),
       has_database_privilege(:'notif','pesca_core','CONNECT'),
       has_database_privilege(:'relay','pesca_notifications','CONNECT');
SQL
"""


def verificar(admin: str, vendedor: str, comprador: str, pedido: str) -> None:
    api = prueba.api
    ventas = C + "/reportes/ventas"
    ruta = C + f"/trazabilidad/pedidos/{pedido}"
    captura = api("GET", C + "/reportes/capturas", 200, vendedor)
    assert captura["total"] >= 2
    api("GET", C + "/reportes/inventario", 403, comprador)
    api("GET", C + "/reportes/capturas", 403, comprador)
    api("GET", C + "/reportes/ventas", 401)
    ajeno = prueba.crear_usuario("RESTAURANTE")
    api("GET", ruta, 404, ajeno)
    assert api("GET", ventas, 200, ajeno)["total"] == 0
    entrada = api("GET", ruta, 200, comprador)
    assert [m["tipo"] for m in entrada["lotes"][0]["movimientos"]] == [
        "COMPROMISO",
        "DESPACHO",
    ]
    assert "auditoria" not in entrada["lotes"][0]
    lote = entrada["lotes"][0]["origen"]["id"]
    api("GET", C + f"/trazabilidad/lotes/{lote}", 404, comprador)
    traza_admin = api("GET", ruta, 200, admin)
    assert (
        traza_admin["lotes"][0]["auditoria"]
        and traza_admin["despacho"]["fecha_entrega"]
    )
    assert api("GET", ruta, 200, vendedor)["lotes"]
    assert Decimal(
        api("GET", ventas, 200, comprador)["indicadores"]["importe"]
    ) == Decimal("90.25")
    assert (
        prueba.compose("exec", "-T", "postgres", "sh", entrada=_ACL).strip() == "f|f|f"
    )
    prueba.compose("exec", "-T", "outbox-relay", "python", "-c", prueba.PERMISOS)
    api("POST", "/internal/v1/sesiones/validar", 404)
    api("POST", N + "/internal/v1/sesiones/validar", 404)
    assert all(
        "hash" not in clave.casefold()
        for clave in api("GET", C + "/usuarios/yo", 200, admin)
    )
    print(
        "Aislamiento entre bases, ACL de Outbox y permisos de reportes y trazas verificados."
    )
    aviso = prueba.lista(comprador)[0]["id"]
    api("PUT", N + f"/notificaciones/{aviso}/lectura", 204, comprador)
    antes = api("GET", ventas, 200, comprador)
    previo = prueba.pendientes(comprador)
    prueba.compose(
        "restart",
        "core-api",
        "notifications",
        "outbox-relay",
        "postgres",
        "rabbitmq",
        "web",
    )
    prueba.compose("up", "-d", "--wait")
    prueba.esperar(
        lambda: api("GET", N + "/salud", 200),
        "Notifications no volvió a estar saludable.",
    )
    assert api("GET", ventas, 200, comprador) == antes
    assert api("GET", ruta, 200, comprador) == entrada
    assert prueba.pendientes(comprador) == previo
    print(
        "Persistencia verificada tras reiniciar los seis servicios con el mismo volumen."
    )
    medir(admin, comprador, ruta)
    limitar()


def medir(admin: str, comprador: str, ruta: str) -> None:
    casos = {
        "catalogo": (C + "/catalogo", comprador),
        "reportes_inventario": (C + "/reportes/inventario", admin),
        "reportes_ventas": (C + "/reportes/ventas", comprador),
        "trazabilidad": (ruta, comprador),
        "notificaciones": (N + "/notificaciones", comprador),
    }

    def consulta(nombre: str) -> float:
        url, actor = casos[nombre]
        reloj = perf_counter()
        prueba.api("GET", url, 200, actor)
        return (perf_counter() - reloj) * 1000

    for nombre in casos:
        consulta(nombre)
    with ThreadPoolExecutor(max_workers=4) as pool:
        resultados = {
            nombre: list(pool.map(consulta, [nombre] * 40)) for nombre in casos
        }
    globales = [t for medidas in resultados.values() for t in medidas]

    def resumen(tiempos: list[float]) -> dict[str, int | float]:
        ordenados = sorted(tiempos)
        return {
            "n": len(tiempos),
            "p95_ms": round(ordenados[math.ceil(0.95 * len(tiempos)) - 1], 2),
            "max_ms": round(max(tiempos), 2),
            "menor_2s": sum(t < 2000 for t in tiempos),
        }

    print(
        "Rendimiento HTTP "
        + json.dumps(
            {
                **{n: resumen(t) for n, t in resultados.items()},
                "global": resumen(globales),
            }
        )
    )


def limitar() -> None:
    solicitud = Request(
        prueba.BASE + C + "/auth/login",
        method="POST",
        data=b'{"correo":"limite-demo@example.org","contrasena":"Simulacion local 123"}',
        headers={"Content-Type": "application/json", "X-Forwarded-For": "192.0.2.123"},
    )
    estados = []
    for _ in range(16):
        try:
            urlopen(solicitud, timeout=10).close()
        except HTTPError as error:
            estados.append(error.code)
            if error.code == 429:
                assert int(error.headers["Retry-After"]) > 0
                assert json.load(error)["codigo"] == "LIMITE_ACCESO"
                break
    assert 401 in estados and estados[-1] == 429 and len(estados) <= 16
    print(
        f"Límite de inicio de sesión verificado en el intento {len(estados)} con HTTP 429 y Retry-After."
    )


def preparar(verificar: bool) -> None:
    os.chdir(Path(__file__).resolve().parents[2])
    proyecto = "pesca-etapa8-verificacion" if verificar else "pesca-demostracion"
    archivo, puerto = PROYECTOS[proyecto]
    destino = Path(archivo)
    if not destino.exists():
        lineas = []
        for linea in Path(".env.example").read_text(encoding="utf-8").splitlines():
            clave, separador, valor = linea.partition("=")
            if separador and valor.startswith("CAMBIAR_"):
                linea = clave + "=" + secrets.token_urlsafe(48)
            if clave == "CREATE_TEST_DB":
                linea = "CREATE_TEST_DB=true"
            lineas.append(linea)
        lineas.append("DEMO_CLAVE=Pdp8-" + secrets.token_urlsafe(48))
        with destino.open("x", encoding="utf-8", newline="\n") as fd:
            fd.write("\n".join(lineas) + "\n")
    clave = next(
        (
            linea.removeprefix("DEMO_CLAVE=")
            for linea in destino.read_text(encoding="utf-8").splitlines()
            if linea.startswith("DEMO_CLAVE=")
        ),
        "",
    )
    if len(clave) < 32:
        raise SystemExit("El archivo aislado necesita una DEMO_CLAVE aleatoria.")
    os.environ.update(
        {
            "PDP_DEMO_PROYECTO": proyecto,
            "PDP_DEMO_ARCHIVO": archivo,
            "WEB_PORT": puerto,
            "WEB_BIND_IP": "127.0.0.1",
            "APP_ENV": "development",
            "ADMIN_INICIAL_CORREO": ADMIN,
            "ADMIN_INICIAL_NOMBRE": "Administración de demostración",
            "ADMIN_INICIAL_CLAVE": clave,
        }
    )
    dc = [
        "docker",
        "compose",
        "--env-file",
        archivo,
        "-p",
        proyecto,
        "-f",
        "compose.yaml",
        "-f",
        "compose.test.yaml",
        "-f",
        "compose.demo.yaml",
    ]

    def compose(*args: str) -> None:
        subprocess.run([*dc, *args], check=True)

    compose("up", "-d", "--wait", "postgres", "rabbitmq")
    compose("build", "--quiet", "core-api", "notifications", "outbox-relay", "web")
    if verificar:
        compose("run", "--rm", "-T", "--no-deps", "core-api", "pytest", "-q")
    for servicio in ("core-api", "notifications"):
        compose(
            "run", "--rm", "-T", "--no-deps", servicio, "alembic", "upgrade", "head"
        )
    compose("exec", "-T", "postgres", "sh", "/opt/pdp/provisionar-relay.sh")
    compose(
        "run",
        "--rm",
        "-T",
        "--no-deps",
        "-e",
        "ADMIN_INICIAL_CORREO",
        "-e",
        "ADMIN_INICIAL_NOMBRE",
        "-e",
        "ADMIN_INICIAL_CLAVE",
        "core-api",
        "python",
        "-m",
        "app.cli",
        "crear-admin",
    )
    compose("up", "-d", "--wait")


def principal() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verificar", action="store_true")
    preparar(parser.parse_args().verificar)
    validar = configurar()
    admin = iniciar(ADMIN)
    vendedor = iniciar(PESCADOR, "PESCADOR")
    comprador = iniciar(RESTAURANTE, "RESTAURANTE")
    pedido = cargar(admin, vendedor, comprador)
    if validar:
        verificar(admin, vendedor, comprador, pedido)
    print(f"Datos de demostración disponibles en {prueba.BASE}.")
    print(f"Cuentas: {ADMIN}, {PESCADOR}, {RESTAURANTE}.")


if __name__ == "__main__":
    principal()
