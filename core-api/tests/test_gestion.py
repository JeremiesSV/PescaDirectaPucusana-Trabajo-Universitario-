from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.composicion import Servicios

CLAVE = "Prueba de cuenta 123"
NUEVA = "Nueva cuenta local 456"
YO = "/api/v1/usuarios/yo"
ADMIN = "/api/v1/administracion/usuarios"
AUDITORIA = "/api/v1/administracion/auditoria"
BARCOS = "/api/v1/embarcaciones"


def registrar(cliente: TestClient, correo: str, rol: str = "PESCADOR") -> dict:
    respuesta = cliente.post(
        "/api/v1/auth/registro",
        json={
            "nombre": correo.split("@")[0],
            "correo": correo,
            "rol": rol,
            "contrasena": CLAVE,
        },
    )
    assert respuesta.status_code == 201
    return respuesta.json()


def ingresar(cliente: TestClient, correo: str, clave: str = CLAVE) -> dict[str, str]:
    respuesta = cliente.post(
        "/api/v1/auth/login", json={"correo": correo, "contrasena": clave}
    )
    assert respuesta.status_code == 200
    return {"Authorization": "Bearer " + respuesta.json()["access_token"]}


@pytest.fixture
def servicios(cliente: TestClient) -> Servicios:
    return cliente.app.state.servicios


@pytest.fixture
def admin(cliente: TestClient, servicios: Servicios) -> dict[str, str]:
    assert servicios.usuarios.crear_admin("Administrador", "admin@example.org", CLAVE)
    return ingresar(cliente, "admin@example.org")


def test_perfil_y_cambio_de_contrasena(
    cliente: TestClient, admin: dict, servicios: Servicios
) -> None:
    cuenta = registrar(cliente, "perfil@example.org", "RESTAURANTE")
    primera = ingresar(cliente, cuenta["correo"])
    segunda = ingresar(cliente, cuenta["correo"])
    datos = {
        "nombre": "Nuevo nombre",
        "correo": "Nuevo@example.org",
        "telefono": "999999999",
    }
    assert (
        cliente.put(
            YO, headers=primera, json={**datos, "rol": "ADMINISTRADOR"}
        ).status_code
        == 422
    )
    assert (
        cliente.put(
            YO, headers=primera, json={**datos, "correo": "admin@example.org"}
        ).status_code
        == 409
    )
    respuesta = cliente.put(YO, headers=primera, json=datos)
    assert respuesta.json()["correo"] == "nuevo@example.org"
    assert cliente.get(YO, headers=primera).json()["nombre"] == datos["nombre"]
    url = YO + "/contrasena"
    assert (
        cliente.put(
            url,
            headers=primera,
            json={
                "contrasena_actual": "incorrecta",
                "contrasena_nueva": NUEVA,
            },
        ).status_code
        == 422
    )
    assert (
        cliente.put(
            url,
            headers=primera,
            json={
                "contrasena_actual": CLAVE,
                "contrasena_nueva": "débil2",
            },
        ).status_code
        == 422
    )
    assert (
        cliente.put(
            url,
            headers=primera,
            json={
                "contrasena_actual": CLAVE,
                "contrasena_nueva": NUEVA,
            },
        ).status_code
        == 204
    )
    assert cliente.get(YO, headers=primera).status_code == 401
    assert cliente.get(YO, headers=segunda).status_code == 401
    assert cliente.post("/api/v1/auth/refresh").status_code == 401
    assert (
        cliente.post(
            "/api/v1/auth/login", json={"correo": datos["correo"], "contrasena": CLAVE}
        ).status_code
        == 401
    )
    ingresar(cliente, datos["correo"], NUEVA)
    with servicios.usuarios.transaccion() as tx:
        usuario = tx.usuarios.por_correo("nuevo@example.org")
        assert usuario and usuario.password_hash.startswith("$argon2id$")
    registros = cliente.get(AUDITORIA, headers=admin)
    assert registros.status_code == 200
    assert {r["accion"] for r in registros.json()["items"]} == {
        "PERFIL_ACTUALIZADO",
        "CONTRASENA_CAMBIADA",
    }
    assert all(
        r["usuario_id"] == r["entidad_id"] == cuenta["id"]
        for r in registros.json()["items"]
    )
    assert NUEVA not in registros.text and "999999999" not in registros.text
    assert (
        cliente.get(
            AUDITORIA, headers=ingresar(cliente, datos["correo"], NUEVA)
        ).status_code
        == 403
    )


def test_listar_roles_estado_y_protecciones(cliente: TestClient, admin: dict) -> None:
    cuenta = registrar(cliente, "mar@example.org")
    registrar(cliente, "mar2@example.org")
    token = ingresar(cliente, cuenta["correo"])
    ruta = ADMIN + "/" + cuenta["id"]
    assert cliente.get(ADMIN, headers=token).status_code == 403
    assert (
        cliente.put(
            ruta, headers=token, json={"rol": "RESTAURANTE", "activo": True}
        ).status_code
        == 403
    )
    res = cliente.get(
        ADMIN,
        headers=admin,
        params={"busqueda": "mar", "rol": "PESCADOR", "activo": True, "tamano": 1},
    )
    assert res.json()["total"] == 2 and len(res.json()["items"]) == 1
    assert cliente.get(ADMIN, headers=admin, params={"tamano": 101}).status_code == 422
    administrador = cliente.get(YO, headers=admin).json()
    assert (
        cliente.put(
            ADMIN + "/" + administrador["id"],
            headers=admin,
            json={"rol": "PESCADOR", "activo": False},
        ).status_code
        == 403
    )
    assert (
        cliente.put(
            ruta, headers=admin, json={"rol": "ADMINISTRADOR", "activo": True}
        ).status_code
        == 403
    )
    assert (
        cliente.put(
            ruta, headers=admin, json={"rol": "RESTAURANTE", "activo": True}
        ).status_code
        == 200
    )
    assert cliente.get(YO, headers=token).status_code == 401
    token = ingresar(cliente, cuenta["correo"])
    assert cliente.get(YO, headers=token).json()["rol"] == "RESTAURANTE"
    assert (
        cliente.put(
            ruta, headers=admin, json={"rol": "RESTAURANTE", "activo": False}
        ).status_code
        == 200
    )
    assert cliente.get(YO, headers=token).status_code == 401
    assert (
        cliente.get(ADMIN, headers=admin, params={"activo": False}).json()["total"] == 1
    )
    assert (
        cliente.put(
            ruta, headers=admin, json={"rol": "RESTAURANTE", "activo": True}
        ).status_code
        == 200
    )
    assert (
        cliente.put(
            ruta, headers=admin, json={"rol": "RESTAURANTE", "activo": True}
        ).status_code
        == 200
    )
    assert cliente.get(AUDITORIA, headers=admin).json()["total"] == 3


def test_embarcaciones_propiedad_matricula_y_estado(
    cliente: TestClient,
    admin: dict,
    servicios: Servicios,
) -> None:
    registrar(cliente, "dueno@example.org")
    registrar(cliente, "ajeno@example.org")
    registrar(cliente, "restaurante@example.org", "RESTAURANTE")
    dueno = ingresar(cliente, "dueno@example.org")
    ajeno = ingresar(cliente, "ajeno@example.org")
    restaurante = ingresar(cliente, "restaurante@example.org")
    datos = {"nombre": "Mar azul", "matricula": " pc-9 "}
    assert cliente.post(BARCOS, headers=admin, json=datos).status_code == 403
    assert cliente.get(BARCOS, headers=restaurante).status_code == 403
    assert (
        cliente.post(
            BARCOS, headers=dueno, json={**datos, "pescador_id": str(uuid4())}
        ).status_code
        == 422
    )
    respuesta = cliente.post(BARCOS, headers=dueno, json=datos)
    assert respuesta.status_code == 201
    barco = respuesta.json()
    assert barco["estado_operativo"] == "Registrada" and barco["matricula"] == "PC-9"
    assert cliente.post(BARCOS, headers=ajeno, json=datos).status_code == 409
    assert cliente.get(BARCOS, headers=ajeno).json()["total"] == 0
    ruta = BARCOS + "/" + barco["id"]
    assert cliente.put(ruta, headers=ajeno, json=datos).status_code == 404
    assert cliente.put(ruta, headers=admin, json=datos).status_code == 403
    assert (
        cliente.put(
            ruta, headers=dueno, json={**datos, "nombre": "Mar abierto"}
        ).json()["nombre"]
        == "Mar abierto"
    )
    assert (
        cliente.get(BARCOS, headers=admin, params={"busqueda": "PC-9"}).json()["total"]
        == 1
    )
    # Solo se simula el contrato de lectura futuro dentro de la transacción de prueba.
    with servicios.usuarios.transaccion() as tx:
        tx.usuarios.bd.execute(
            text(
                "CREATE TEMP TABLE turnos_desembarque (id uuid, embarcacion_id uuid, "
                "estado varchar, fecha_solicitud timestamptz)"
            )
        )
        tx.usuarios.bd.execute(
            text(
                "INSERT INTO turnos_desembarque VALUES "
                "('00000000-0000-0000-0000-000000000001', :id, 'EN_ESPERA', now()),"
                "('00000000-0000-0000-0000-000000000002', :id, 'ATRACADA', now())"
            ),
            {"id": barco["id"]},
        )
    assert (
        cliente.get(BARCOS, headers=admin).json()["items"][0]["estado_operativo"]
        == "Atracada"
    )
    registros = cliente.get(AUDITORIA, headers=admin).json()["items"]
    assert {r["accion"] for r in registros} == {
        "EMBARCACION_REGISTRADA",
        "EMBARCACION_ACTUALIZADA",
    }
    assert all(
        r["entidad_id"] == barco["id"] and r["usuario_id"] == barco["pescador_id"]
        for r in registros
    )
