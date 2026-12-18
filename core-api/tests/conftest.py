import os
from collections.abc import Iterator
from secrets import token_urlsafe

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import URL, Engine, text

from app.config import Configuracion
from app.infrastructure.database.conexion import crear_motor
from app.main import crear_app


@pytest.fixture(scope="session")
def config() -> Configuracion:
    return Configuracion(
        app_env="development",
        core_db_user="usuario_local",
        core_db_password=token_urlsafe(32),
        jwt_secret=token_urlsafe(32),
        argon2_time_cost=1,
        argon2_memory_cost=8192,
        argon2_parallelism=1,
    )


@pytest.fixture(scope="session")
def motor() -> Iterator[Engine]:
    rol = os.getenv("TEST_DB_USER")
    clave = os.getenv("TEST_DB_PASSWORD")
    roles_comerciales = {
        os.getenv("CORE_DB_USER"),
        os.getenv("NOTIF_DB_USER"),
        os.getenv("POSTGRES_USER"),
    }
    if (
        os.getenv("APP_ENV") != "development"
        or not rol
        or not clave
        or rol in roles_comerciales
    ):
        pytest.fail("Configura un rol exclusivo y la base de pruebas en desarrollo.")
    url = URL.create(
        "postgresql+psycopg",
        username=rol,
        password=clave,
        host="postgres",
        database="pesca_core_test",
    )
    motor = crear_motor(url)
    try:
        with motor.begin() as conexion:
            destino = conexion.execute(
                text(
                    "SELECT current_database(), current_user, pg_get_userbyid(datdba), "
                    "has_database_privilege(current_user, 'pesca_core', 'CONNECT'), "
                    "has_database_privilege(current_user, 'pesca_notifications', 'CONNECT') "
                    "FROM pg_database WHERE datname = current_database()"
                )
            ).one()
            if tuple(destino) != ("pesca_core_test", rol, rol, False, False):
                pytest.fail(
                    "La conexión no apunta a la base y al rol exclusivos de pruebas."
                )
            alembic = Config("alembic.ini", attributes={"connection": conexion})
            command.upgrade(alembic, "head")
        yield motor
    finally:
        motor.dispose()


@pytest.fixture
def cliente(config: Configuracion, motor: Engine) -> Iterator[TestClient]:
    with motor.connect() as conexion, conexion.begin() as tx:
        # Cada transacción de la API confirma un SAVEPOINT dentro de la prueba.
        from sqlalchemy.orm import sessionmaker

        from app.infrastructure.repositories.auth import preparar_transacciones

        app = crear_app(config, motor)
        with TestClient(app) as cliente:
            sesiones = sessionmaker(
                bind=conexion, join_transaction_mode="create_savepoint"
            )
            transaccion = preparar_transacciones(sesiones)
            app.state.servicios.usuarios.transaccion = transaccion
            app.state.servicios.autenticacion.transaccion = transaccion
            app.state.servicios.perfiles.transaccion = transaccion
            app.state.servicios.administracion.transaccion = transaccion
            app.state.servicios.embarcaciones.transaccion = transaccion
            app.state.servicios.desembarque.transaccion = transaccion
            app.state.servicios.especies.transaccion = transaccion
            app.state.servicios.lotes.transaccion = transaccion
            app.state.servicios.pedidos.transaccion = transaccion
            app.state.servicios.pagos.transaccion = transaccion
            app.state.servicios.reportes.transaccion = transaccion
            yield cliente
        tx.rollback()
