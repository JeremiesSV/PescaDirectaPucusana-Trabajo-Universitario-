from secrets import token_urlsafe

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import Configuracion
from app.main import crear_app


@pytest.mark.parametrize(
    "cambios",
    [
        {"cookie_secure": False},
        {"jwt_secret": "CAMBIAR_JWT_SECRET"},
        {"core_db_password": "corta"},
    ],
)
def test_produccion_rechaza_configuracion_insegura(
    config: Configuracion, cambios: dict[str, str | bool]
) -> None:
    datos = config.model_dump()
    datos.update(app_env="production", cookie_secure=True)
    datos.update(cambios)
    with pytest.raises(ValidationError):
        Configuracion.model_validate(datos)


def test_openapi_publicado_solo_en_desarrollo(config: Configuracion) -> None:
    with TestClient(crear_app(config)) as cliente:
        docs = cliente.get("/api/v1/docs")
        assert docs.status_code == 200
        assert "Contrato OpenAPI" in docs.text
        assert (
            "/api/v1/auth/registro"
            in cliente.get("/api/v1/openapi.json").json()["paths"]
        )
    produccion = Configuracion.model_validate(
        {
            **config.model_dump(),
            "app_env": "production",
            "cookie_secure": True,
            "core_db_password": token_urlsafe(32),
        }
    )
    with TestClient(crear_app(produccion)) as cliente:
        assert cliente.get("/api/v1/docs").status_code == 404
        assert cliente.get("/api/v1/openapi.json").status_code == 404
