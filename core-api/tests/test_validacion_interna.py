from secrets import token_urlsafe

from fastapi.testclient import TestClient
from pydantic import SecretStr
from test_gestion import ingresar, registrar

RUTA = "/internal/v1/sesiones/validar"


def test_servicio_validacion_y_revocacion(cliente: TestClient) -> None:
    usuario = registrar(cliente, "sesiones@example.org", "RESTAURANTE")
    token = ingresar(cliente, usuario["correo"])
    clave = token_urlsafe(32)
    cliente.app.state.config.internal_auth_secret = SecretStr(clave)
    servicio = {"X-Servicio-Clave": clave}
    assert cliente.post(RUTA, headers=token).status_code == 401
    assert cliente.post(RUTA, headers=servicio).status_code == 401
    assert cliente.post(RUTA, headers={**token, **servicio}).json() == {
        "usuario_id": usuario["id"],
        "rol": "RESTAURANTE",
    }
    assert RUTA not in cliente.get("/api/v1/openapi.json").json()["paths"]
    assert cliente.post("/api/v1/auth/logout", headers=token).status_code == 204
    assert cliente.post(RUTA, headers={**token, **servicio}).status_code == 401
