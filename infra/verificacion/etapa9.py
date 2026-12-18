"""Levanta una demostración ficticia de pagos con sus propios volúmenes."""

import os
import secrets
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from urllib.error import HTTPError

import etapa8 as comercial

PROYECTO = "pesca-etapa9-pagos-verificacion"
ARCHIVO = ".env.verificacion-etapa9"
PUERTO = 18094
prueba = comercial.prueba


def preparar() -> None:
    os.chdir(Path(__file__).resolve().parents[2])
    ruta = Path(ARCHIVO)
    if ruta.is_symlink() or ruta.is_junction():
        raise SystemExit("La configuración aislada debe ser un archivo local.")
    subprocess.run(["git", "check-ignore", "-q", "--", ARCHIVO], check=True)
    ejemplo = Path(".env.example").read_text(encoding="utf-8").splitlines()
    if not ruta.exists():
        for recurso in (["ps", "-aq"], ["volume", "ls", "-q"]):
            existentes = subprocess.check_output(
                [
                    "docker",
                    *recurso,
                    "--filter",
                    f"label=com.docker.compose.project={PROYECTO}",
                ]
            )
            if existentes.strip():
                raise SystemExit("El nombre de proyecto aislado ya tiene recursos.")
        with socket.socket() as s:
            s.bind(("127.0.0.1", PUERTO))
        lineas = []
        for linea in ejemplo:
            clave, _, valor = linea.partition("=")
            if valor.startswith("CAMBIAR_"):
                linea = f"{clave}={secrets.token_urlsafe(48)}"
            elif clave.endswith("_USER"):
                linea = f"{clave}=pdp9_{secrets.token_hex(8)}"
            elif clave == "CREATE_TEST_DB":
                linea = "CREATE_TEST_DB=true"
            lineas.append(linea)
        lineas.append("DEMO_CLAVE=Pdp9-" + secrets.token_urlsafe(48))
        with ruta.open("x", encoding="utf-8", newline="\n") as archivo:
            archivo.write("\n".join(lineas) + "\n")

    for linea in ejemplo:
        clave, separador, _ = linea.partition("=")
        if separador:
            os.environ.pop(clave, None)
    for clave in tuple(os.environ):
        if clave.startswith("COMPOSE_"):
            os.environ.pop(clave)
    clave_demo = next(
        linea.partition("=")[2]
        for linea in ruta.read_text(encoding="utf-8").splitlines()
        if linea.startswith("DEMO_CLAVE=")
    )
    os.environ.update(
        WEB_PORT=str(PUERTO),
        WEB_BIND_IP="127.0.0.1",
        APP_ENV="development",
        ADMIN_INICIAL_CORREO=comercial.ADMIN,
        ADMIN_INICIAL_NOMBRE="Administración de demostración",
        ADMIN_INICIAL_CLAVE=clave_demo,
    )
    prueba.DC = [
        "docker",
        "compose",
        "--env-file",
        ARCHIVO,
        "-p",
        PROYECTO,
        "-f",
        "compose.yaml",
        "-f",
        "compose.test.yaml",
        "-f",
        "compose.demo.yaml",
    ]
    prueba.BASE = f"http://127.0.0.1:{PUERTO}"

    def compose(*args: str) -> None:
        subprocess.run([*prueba.DC, *args], check=True)

    compose("up", "-d", "--wait", "postgres", "rabbitmq")
    compose("build", "--quiet")
    compose("run", "--rm", "-T", "--no-deps", "core-api", "pytest", "-q", "--tb=line")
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
    assert prueba.compose("port", "web", "80").strip() == f"127.0.0.1:{PUERTO}"


def concurrencia(ruta: str, token: str, creado: int, datos: object = None) -> None:
    def enviar(_: int) -> int:
        try:
            prueba.api("POST", ruta, creado, token, datos)
        except AssertionError as error:
            (detalle,) = error.args
            assert detalle[2] == 409, detalle
            return 409
        except HTTPError as error:
            assert error.code == 409
            return 409
        return creado

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(enviar, range(2))) == [creado, 409]


def principal() -> None:
    preparar()
    admin = comercial.iniciar(comercial.ADMIN)
    vendedor = comercial.iniciar(comercial.PESCADOR, "PESCADOR")
    comprador = comercial.iniciar(comercial.RESTAURANTE, "RESTAURANTE")
    pedido = comercial.cargar(admin, vendedor, comprador)
    raiz = comercial.C + f"/pedidos/{pedido}"
    ruta = raiz + "/pago"
    antes = prueba.api("GET", raiz, 200, comprador)
    acordado = Decimal(antes["resumen"]["total"])
    ventas = prueba.api("GET", comercial.C + "/reportes/ventas", 200, admin)
    pago = prueba.api("GET", ruta, 200, comprador)
    if pago["estado"] == "PENDIENTE":
        concurrencia(ruta, comprador, 201, {"metodo": "YAPE"})
        pago = prueba.api("GET", ruta, 200, vendedor)
        assert pago["estado"] == "POR_CONFIRMAR"
        print("Declaración concurrente: un registro y un conflicto.")
    prueba.api("POST", ruta + "/confirmar", 403, admin)
    if pago["estado"] == "POR_CONFIRMAR":
        concurrencia(ruta + "/confirmar", vendedor, 200)
        print("Confirmación concurrente: una confirmación y un conflicto.")
    prueba.compose("restart", "core-api")
    prueba.compose("up", "-d", "--wait")
    confirmado = prueba.api("GET", ruta, 200, admin)
    assert confirmado["estado"] == "CONFIRMADO"
    assert Decimal(confirmado["importe"]) == acordado
    assert prueba.api("GET", raiz, 200, comprador) == antes
    assert prueba.api("GET", comercial.C + "/reportes/ventas", 200, admin) == ventas
    print(f"Pedido entregado {pedido}. Pago confirmado de S/ {acordado}.")
    print(
        f"Demostración en {prueba.BASE}. Usa las tres cuentas demo y DEMO_CLAVE en {ARCHIVO}."
    )


if __name__ == "__main__":
    principal()
