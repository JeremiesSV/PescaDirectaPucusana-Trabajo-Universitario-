from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy import URL

from app.config_pedidos import ParametrosPedidos


class Configuracion(BaseSettings):
    model_config = SettingsConfigDict(hide_input_in_errors=True)

    app_env: Literal["development", "production"] = "development"
    core_db_name: Literal["pesca_core"] = "pesca_core"
    core_db_user: str = Field(min_length=1)
    core_db_password: SecretStr
    jwt_secret: SecretStr
    internal_auth_secret: SecretStr | None = None
    jwt_issuer: str = Field(default="pesca-directa-pucusana", min_length=1)
    jwt_audience: str = Field(default="pesca-directa-web", min_length=1)
    cookie_secure: bool = False
    access_token_minutes: int = Field(default=15, gt=0)
    refresh_token_days: int = Field(default=7, gt=0)
    argon2_time_cost: int = Field(default=3, ge=1)
    argon2_memory_cost: int = Field(default=65536, ge=8)
    argon2_parallelism: int = Field(default=4, ge=1)
    cors_origins: list[str] = Field(default_factory=list)
    pedidos_parametros: Annotated[ParametrosPedidos, NoDecode] = Field(
        default_factory=ParametrosPedidos
    )

    @field_validator("pedidos_parametros", mode="before")
    @classmethod
    def interpretar_parametros(cls, valor: object) -> object:
        if isinstance(valor, str):
            return ParametrosPedidos.model_validate_json(valor or "{}")
        return valor

    @field_validator("internal_auth_secret", mode="before")
    @classmethod
    def permitir_inicio_sin_servicio(cls, valor: object) -> object:
        return None if valor == "" else valor

    @model_validator(mode="after")
    def validar_seguridad(self) -> "Configuracion":
        jwt = self.jwt_secret.get_secret_value()
        bd = self.core_db_password.get_secret_value()
        if self.internal_auth_secret is not None:
            interno = self.internal_auth_secret.get_secret_value()
            if (
                len(interno.encode()) < 32
                or interno.startswith("CAMBIAR_")
                or interno == jwt
            ):
                raise ValueError(
                    "INTERNAL_AUTH_SECRET requiere un secreto independiente de al menos 32 bytes."
                )
        if len(jwt.encode()) < 32 or jwt.startswith("CAMBIAR_"):
            raise ValueError("JWT_SECRET requiere al menos 32 bytes y un valor propio.")
        if self.argon2_memory_cost < 8 * self.argon2_parallelism:
            raise ValueError("La memoria Argon2 requiere al menos 8 KiB por hilo.")
        if self.app_env == "production" and (
            not self.cookie_secure or len(bd.encode()) < 32 or bd.startswith("CAMBIAR_")
        ):
            raise ValueError(
                "Producción requiere cookie Secure y una clave de BD segura."
            )
        if "*" in self.cors_origins:
            raise ValueError("CORS requiere orígenes explícitos.")
        return self

    @property
    def url_bd(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.core_db_user,
            password=self.core_db_password.get_secret_value(),
            host="postgres",
            database=self.core_db_name,
        )


@lru_cache
def obtener_configuracion() -> Configuracion:
    return Configuracion()
