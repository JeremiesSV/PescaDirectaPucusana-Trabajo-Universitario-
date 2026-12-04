from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from test_gestion import CLAVE, ingresar, registrar

from app.application.services.desembarque import validar_especie_publicable
from app.composicion import Servicios, preparar_servicios
from app.config import Configuracion
from app.domain.errores import EspecieNoPublicable
from app.main import crear_app

BARCOS = "/api/v1/embarcaciones"
TURNOS = "/api/v1/turnos-desembarque"
ESPECIES = "/api/v1/especies"


def barco(cliente: TestClient, token: dict[str, str]) -> str:
    respuesta = cliente.post(
        BARCOS, headers=token, json={"nombre": "Pelícano", "matricula": uuid4().hex}
    )
    assert respuesta.status_code == 201
    return respuesta.json()["id"]


def turno(cliente: TestClient, token: dict[str, str], id: str) -> dict:
    respuesta = cliente.post(TURNOS, headers=token, json={"embarcacion_id": id})
    assert respuesta.status_code == 201
    return respuesta.json()


def avanzar(cliente: TestClient, token: dict[str, str], id: str, estado: str) -> int:
    return cliente.put(
        TURNOS + "/" + id + "/estado", headers=token, json={"estado": estado}
    ).status_code


def test_ciclos_fifo_permisos_y_auditoria(cliente: TestClient) -> None:
    servicios: Servicios = cliente.app.state.servicios
    assert servicios.usuarios.crear_admin("Administrador", "admin@example.org", CLAVE)
    admin = ingresar(cliente, "admin@example.org")
    registrar(cliente, "uno@example.org")
    registrar(cliente, "dos@example.org")
    registrar(cliente, "rest@example.org", "RESTAURANTE")
    uno = ingresar(cliente, "uno@example.org")
    dos = ingresar(cliente, "dos@example.org")
    restaurante = ingresar(cliente, "rest@example.org")
    primero, segundo = barco(cliente, uno), barco(cliente, dos)
    assert cliente.get(TURNOS, headers=restaurante).status_code == 403
    assert (
        cliente.post(TURNOS, headers=dos, json={"embarcacion_id": primero}).status_code
        == 404
    )
    assert (
        cliente.post(
            TURNOS, headers=admin, json={"embarcacion_id": primero}
        ).status_code
        == 403
    )
    inicial, siguiente = turno(cliente, uno, primero), turno(cliente, dos, segundo)
    assert siguiente["posicion"] == 2
    assert cliente.get(TURNOS, headers=dos).json()["items"] == [siguiente]
    assert cliente.get(TURNOS, headers=admin).json()["total"] == 2
    assert avanzar(cliente, admin, siguiente["id"], "ATRACADA") == 409
    assert avanzar(cliente, uno, inicial["id"], "ATRACADA") == 403
    assert avanzar(cliente, admin, inicial["id"], "DESEMBARCANDO") == 409
    assert (
        cliente.post(TURNOS, headers=uno, json={"embarcacion_id": primero}).status_code
        == 409
    )
    for estado in ("ATRACADA", "DESEMBARCANDO", "DESEMBARQUE_FINALIZADO", "DESPACHADA"):
        assert avanzar(cliente, admin, inicial["id"], estado) == 200
    anterior = cliente.get(TURNOS, headers=uno, params={"vista": "historial"}).json()[
        "items"
    ][0]
    assert (
        anterior["id"] == inicial["id"]
        and anterior["fecha_inicio"]
        and anterior["fecha_fin"]
    )
    assert cliente.get(TURNOS, headers=dos).json()["items"][0]["posicion"] == 1
    nuevo = turno(cliente, uno, primero)
    assert nuevo["id"] != inicial["id"] and nuevo["orden"] > siguiente["orden"]
    assert (
        cliente.get(BARCOS, headers=uno).json()["items"][0]["estado_operativo"]
        == "En espera"
    )
    auditoria = cliente.get("/api/v1/administracion/auditoria", headers=admin).json()[
        "items"
    ]
    assert sum(a["accion"] == "TURNO_AVANZADO" for a in auditoria) == 4


def test_especies_restricciones_y_regla_de_publicacion(cliente: TestClient) -> None:
    servicios: Servicios = cliente.app.state.servicios
    assert servicios.usuarios.crear_admin("Administrador", "admin@example.org", CLAVE)
    admin = ingresar(cliente, "admin@example.org")
    registrar(cliente, "pescador@example.org")
    pescador = ingresar(cliente, "pescador@example.org")
    assert cliente.get(ESPECIES, headers=pescador).status_code == 403
    datos = {"nombre": "Caballa", "categoria": "Pelágicos", "activa": True}
    r = cliente.post(ESPECIES, headers=admin, json=datos)
    assert r.status_code == 201
    especie = r.json()["id"]
    assert (
        cliente.post(
            ESPECIES, headers=admin, json={**datos, "nombre": "caballa"}
        ).status_code
        == 409
    )
    hoy = datetime.now(ZoneInfo("America/Lima")).date()
    manana = hoy + timedelta(days=1)
    ruta = ESPECIES + "/" + especie + "/restricciones"
    periodo = {
        "fecha_inicio": str(hoy),
        "fecha_fin": str(hoy),
        "motivo": "Prueba aislada",
    }
    assert (
        cliente.post(
            ruta, headers=admin, json={**periodo, "fecha_inicio": str(manana)}
        ).status_code
        == 422
    )
    assert cliente.post(ruta, headers=pescador, json=periodo).status_code == 403
    r = cliente.post(ruta, headers=admin, json=periodo)
    assert r.status_code == 201 and r.json()["vigente"] is True
    assert (
        cliente.get(ruta, headers=admin, params={"vigente": True}).json()["total"] == 1
    )
    with servicios.especies.transaccion() as tx:
        with pytest.raises(EspecieNoPublicable):
            validar_especie_publicable(tx, UUID(especie), hoy)
        validar_especie_publicable(tx, UUID(especie), manana)
    assert (
        cliente.put(
            ruta + "/" + r.json()["id"],
            headers=admin,
            json={
                **periodo,
                "fecha_inicio": str(manana),
                "fecha_fin": str(manana),
            },
        ).status_code
        == 200
    )
    assert (
        cliente.get(ruta, headers=admin, params={"vigente": False}).json()["total"] == 1
    )
    assert (
        cliente.put(
            ESPECIES + "/" + especie, headers=admin, json={**datos, "activa": False}
        ).status_code
        == 200
    )
    assert (
        cliente.get(
            ESPECIES, headers=admin, params={"activa": False, "busqueda": "caba"}
        ).json()["total"]
        == 1
    )
    with servicios.especies.transaccion() as tx, pytest.raises(EspecieNoPublicable):
        validar_especie_publicable(tx, UUID(especie), hoy)


def test_concurrencia_turno_unico_y_primer_turno(
    config: Configuracion, motor: Engine
) -> None:
    servicios = preparar_servicios(config, motor)
    correos = [f"{uuid4()}@example.org" for _ in range(3)]
    app = crear_app(config, motor)

    def competir(accion) -> list[int]:
        barrera = Barrier(2)

        def ejecutar(i: int) -> int:
            barrera.wait(timeout=5)
            return accion(i)

        with ThreadPoolExecutor(max_workers=2) as pool:
            return sorted(pool.map(ejecutar, range(2)))

    try:
        with TestClient(app) as cliente:
            registrar(cliente, correos[0])
            pescador = ingresar(cliente, correos[0])
            admin = []
            for correo in correos[1:]:
                assert servicios.usuarios.crear_admin("Administrador", correo, CLAVE)
                admin.append(ingresar(cliente, correo))
            primero, segundo = barco(cliente, pescador), barco(cliente, pescador)
            assert competir(
                lambda _: cliente.post(
                    TURNOS, headers=pescador, json={"embarcacion_id": primero}
                ).status_code
            ) == [201, 409]
            segundo_turno = turno(cliente, pescador, segundo)
            primero_turno = cliente.get(TURNOS, headers=admin[0]).json()["items"][0]
            assert competir(
                lambda i: avanzar(cliente, admin[i], segundo_turno["id"], "ATRACADA")
            ) == [409, 409]
            assert competir(
                lambda i: avanzar(cliente, admin[i], primero_turno["id"], "ATRACADA")
            ) == [200, 409]
            assert avanzar(cliente, admin[0], segundo_turno["id"], "ATRACADA") == 200
    finally:
        with motor.begin() as cn:
            ids = list(
                cn.execute(
                    text("SELECT id FROM usuarios WHERE correo = ANY(:correos)"),
                    {"correos": correos},
                ).scalars()
            )
            if ids:
                for consulta in (
                    "DELETE FROM registros_auditoria WHERE usuario_id = ANY(:ids)",
                    "DELETE FROM turnos_desembarque WHERE embarcacion_id IN (SELECT id FROM embarcaciones WHERE pescador_id = ANY(:ids))",
                    "DELETE FROM embarcaciones WHERE pescador_id = ANY(:ids)",
                    "DELETE FROM sesiones WHERE usuario_id = ANY(:ids)",
                    "DELETE FROM usuarios WHERE id = ANY(:ids)",
                ):
                    cn.execute(text(consulta), {"ids": ids})
