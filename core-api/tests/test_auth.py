from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from threading import Barrier
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app import cli
from app.config import Configuracion
from app.domain.entities.usuario import RolUsuario
from app.infrastructure.security.gestores import GestorContrasenas
from app.main import crear_app

_AUTH = "/api/v1/auth"
_YO = "/api/v1/usuarios/yo"
_RESUMEN = "/api/v1/administracion/resumen-usuarios"
_COOKIE = "pdp_refresh"
_CLAVE = " Contraseña64 "


def _datos(
    rol: str = "PESCADOR", correo: str = "Persona@example.org"
) -> dict[str, str]:
    return {"nombre": "Persona", "correo": correo, "contrasena": _CLAVE, "rol": rol}


def _login(
    cliente: TestClient, correo: str = "persona@example.org", clave: str = _CLAVE
):
    return cliente.post(f"{_AUTH}/login", json={"correo": correo, "contrasena": clave})


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def servicios(cliente: TestClient):
    return cliente.app.state.servicios


@pytest.mark.parametrize("rol", ["PESCADOR", "RESTAURANTE"])
def test_registro_y_login(cliente: TestClient, servicios, rol: str) -> None:
    registro = cliente.post(f"{_AUTH}/registro", json=_datos(rol))
    assert registro.status_code == 201
    assert registro.json()["correo"] == "persona@example.org"
    assert "password_hash" not in registro.json()
    assert _COOKIE not in registro.cookies
    with servicios.usuarios.transaccion() as tx:
        usuario = tx.usuarios.por_correo("persona@example.org")
        assert usuario and usuario.password_hash.startswith("$argon2id$")
    login = _login(cliente)
    assert login.status_code == 200
    cookie = login.headers["set-cookie"]
    assert (
        "HttpOnly" in cookie
        and "SameSite=strict" in cookie
        and "Path=/api/v1/auth" in cookie
    )
    assert login.headers["cache-control"] == "no-store"
    assert "refresh_token" not in login.json()
    acceso = login.json()["access_token"]
    assert cliente.get(_YO, headers=_bearer(acceso)).json()["rol"] == rol
    assert cliente.get(_RESUMEN, headers=_bearer(acceso)).status_code == 403


def test_registro_duplicado(cliente: TestClient) -> None:
    assert cliente.post(f"{_AUTH}/registro", json=_datos()).status_code == 201
    respuesta = cliente.post(
        f"{_AUTH}/registro", json=_datos(correo="PERSONA@EXAMPLE.ORG")
    )
    assert respuesta.status_code == 409
    assert respuesta.json()["codigo"] == "CORREO_DUPLICADO"


@pytest.mark.parametrize(
    ("campo", "valor", "estado"),
    [
        ("rol", "ADMINISTRADOR", 403),
        ("rol", "INVITADO", 422),
        ("contrasena", "soloLetras", 422),
        ("contrasena", "abc1", 422),
        ("correo", "correo-invalido", 422),
        ("nombre", " ", 422),
    ],
)
def test_registro_invalido(
    cliente: TestClient, campo: str, valor: str, estado: int
) -> None:
    datos = _datos()
    datos[campo] = valor
    respuesta = cliente.post(f"{_AUTH}/registro", json=datos)
    assert respuesta.status_code == estado
    if estado == 422:
        assert respuesta.json()["detalles"][0]["campo"] == campo


def test_login_generico_e_inactivo(cliente: TestClient, servicios) -> None:
    cliente.post(f"{_AUTH}/registro", json=_datos())
    errada = _login(cliente, clave=_CLAVE.strip())
    inexistente = _login(cliente, "ausente@example.org")
    assert errada.status_code == inexistente.status_code == 401
    assert errada.json() == inexistente.json()
    with servicios.usuarios.transaccion() as tx:
        bd = tx.usuarios.bd
        bd.execute(
            text("UPDATE usuarios SET activo=false WHERE correo=:correo"),
            {"correo": "persona@example.org"},
        )
    assert _login(cliente).status_code == 403
    assert _login(cliente, clave="contraseña errada").status_code == 401


def test_jwt_invalido(cliente: TestClient, config: Configuracion) -> None:
    assert cliente.get(_YO).status_code == 401
    cliente.post(f"{_AUTH}/registro", json=_datos())
    token = _login(cliente).json()["access_token"]
    assert cliente.get(_YO, headers=_bearer(token + "alterado")).status_code == 401
    claims = jwt.decode(token, options={"verify_signature": False})
    sin_firma = jwt.encode(claims, "", algorithm="none")
    assert cliente.get(_YO, headers=_bearer(sin_firma)).status_code == 401
    for campo, valor in (
        ("exp", datetime.now(UTC) - timedelta(seconds=1)),
        ("iss", "distinto"),
        ("aud", "distinta"),
        ("typ", "renovacion"),
    ):
        alterado = jwt.encode(
            {**claims, campo: valor},
            config.jwt_secret.get_secret_value(),
            algorithm="HS256",
        )
        assert cliente.get(_YO, headers=_bearer(alterado)).status_code == 401


@pytest.mark.parametrize("por_cookie", [True, False])
def test_cierre_inmediato_e_idempotente(cliente: TestClient, por_cookie: bool) -> None:
    cliente.post(f"{_AUTH}/registro", json=_datos())
    acceso = _login(cliente).json()["access_token"]
    if not por_cookie:
        cliente.cookies.clear()
    salida = cliente.post(
        f"{_AUTH}/logout", headers={} if por_cookie else _bearer(acceso)
    )
    assert salida.status_code == 204
    assert "Max-Age=0" in salida.headers["set-cookie"]
    assert cliente.post(f"{_AUTH}/logout").status_code == 204
    assert cliente.get(_YO, headers=_bearer(acceso)).status_code == 401


def test_rotacion_y_reutilizacion(cliente: TestClient, servicios) -> None:
    cliente.post(f"{_AUTH}/registro", json=_datos())
    login = _login(cliente)
    viejo = login.cookies[_COOKIE]
    acceso = login.json()["access_token"]
    sesion_id = jwt.decode(acceso, options={"verify_signature": False})["sid"]
    with servicios.usuarios.transaccion() as tx:
        consulta = text("SELECT * FROM sesiones WHERE id=:id")
        anterior = tx.usuarios.bd.execute(consulta, {"id": sesion_id}).mappings().one()
        assert anterior["refresh_token_hash"] == sha256(viejo.encode()).hexdigest()
    assert (
        cliente.post(
            f"{_AUTH}/refresh", headers={"Cookie": "pdp_refresh=desconocido"}
        ).status_code
        == 401
    )
    assert cliente.get(_YO, headers=_bearer(acceso)).status_code == 200
    rotado = cliente.post(f"{_AUTH}/refresh")
    assert rotado.status_code == 200 and rotado.cookies[_COOKIE] != viejo
    reutilizado = cliente.post(
        f"{_AUTH}/refresh", headers={"Cookie": f"{_COOKIE}={viejo}"}
    )
    assert reutilizado.status_code == 401
    assert (
        cliente.get(_YO, headers=_bearer(rotado.json()["access_token"])).status_code
        == 401
    )
    with servicios.usuarios.transaccion() as tx:
        nueva = tx.usuarios.bd.execute(consulta, {"id": sesion_id}).mappings().one()
        assert nueva["fecha_expiracion"] == anterior["fecha_expiracion"]
        assert nueva["refresh_hashes_usados"] == [anterior["refresh_token_hash"]]
        assert nueva["motivo_revocacion"] == "ROTACION_REUTILIZADA"


def test_renovaciones_concurrentes(config: Configuracion, motor: Engine) -> None:
    correo = f"{uuid4()}@example.org"
    app = crear_app(config, motor)
    with TestClient(app) as cliente:
        registro = cliente.post(f"{_AUTH}/registro", json=_datos(correo=correo))
        assert registro.status_code == 201
        usuario_id = registro.json()["id"]
        try:
            login = _login(cliente, correo)
            refresh = login.cookies[_COOKIE]
            barrera = Barrier(2)

            def renovar() -> int:
                barrera.wait(timeout=5)
                return cliente.post(
                    f"{_AUTH}/refresh", headers={"Cookie": f"{_COOKIE}={refresh}"}
                ).status_code

            with ThreadPoolExecutor(max_workers=2) as hilos:
                resultados = list(hilos.map(lambda _: renovar(), range(2)))
            assert sorted(resultados) == [200, 401]
            assert (
                cliente.get(
                    _YO, headers=_bearer(login.json()["access_token"])
                ).status_code
                == 401
            )
        finally:
            with motor.begin() as conexion:
                conexion.execute(
                    text("DELETE FROM sesiones WHERE usuario_id=:id"),
                    {"id": usuario_id},
                )
                conexion.execute(
                    text("DELETE FROM usuarios WHERE id=:id"), {"id": usuario_id}
                )


def test_cli_resumen_y_rol_vigente(
    cliente: TestClient, servicios, monkeypatch, capsys, motor: Engine
) -> None:
    monkeypatch.setenv("ADMIN_INICIAL_CORREO", "Admin@example.org")
    monkeypatch.setenv("ADMIN_INICIAL_NOMBRE", "Administración")
    monkeypatch.setenv("ADMIN_INICIAL_CLAVE", _CLAVE)
    monkeypatch.setattr(cli, "obtener_configuracion", lambda: cliente.app.state.config)
    monkeypatch.setattr(cli, "crear_motor", lambda _: motor)
    monkeypatch.setattr(cli, "preparar_servicios", lambda *_: servicios)
    assert cli.crear_admin() == 0
    assert cli.crear_admin() == 0
    salida = capsys.readouterr().out
    assert (
        "Administrador creado." in salida
        and "Ya existe" in salida
        and _CLAVE not in salida
    )
    cliente.post(f"{_AUTH}/registro", json=_datos())
    acceso = _login(cliente, "admin@example.org").json()["access_token"]
    resumen = cliente.get(_RESUMEN, headers=_bearer(acceso))
    assert resumen.status_code == 200
    assert resumen.json() == {
        "total": 2,
        "activos": 2,
        "inactivos": 0,
        "por_rol": {"ADMINISTRADOR": 1, "PESCADOR": 1, "RESTAURANTE": 0},
    }
    with servicios.usuarios.transaccion() as tx:
        tx.usuarios.bd.execute(
            text("UPDATE usuarios SET rol=:rol WHERE correo=:correo"),
            {"rol": RolUsuario.RESTAURANTE.value, "correo": "admin@example.org"},
        )
    assert cliente.get(_RESUMEN, headers=_bearer(acceso)).status_code == 403
    assert cliente.get(_YO, headers=_bearer(acceso)).json()["rol"] == "RESTAURANTE"


def test_rehash(cliente: TestClient, servicios) -> None:
    cliente.post(f"{_AUTH}/registro", json=_datos())
    anterior = GestorContrasenas(2, 8192, 1).generar_hash(_CLAVE)
    with servicios.usuarios.transaccion() as tx:
        tx.usuarios.bd.execute(
            text("UPDATE usuarios SET password_hash=:hash WHERE correo=:correo"),
            {"hash": anterior, "correo": "persona@example.org"},
        )
    assert _login(cliente).status_code == 200
    with servicios.usuarios.transaccion() as tx:
        usuario = tx.usuarios.por_correo("persona@example.org")
        assert usuario and usuario.password_hash != anterior


def test_salud_y_correlacion(cliente: TestClient) -> None:
    respuesta = cliente.get("/api/v1/salud", headers={"X-Correlacion-Id": "prueba-1a"})
    assert respuesta.status_code == 200
    assert respuesta.headers["X-Correlacion-Id"] == "prueba-1a"
    assert respuesta.json()["dependencias"] == {"postgres": "ok"}
