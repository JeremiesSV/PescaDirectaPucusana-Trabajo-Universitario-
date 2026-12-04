import os

from sqlalchemy import URL, create_engine
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine


def url() -> URL:
    return URL.create("postgresql+psycopg", username=os.environ["NOTIF_DB_USER"],
                      password=os.environ["NOTIF_DB_PASSWORD"], host="postgres",
                      database="pesca_notifications")


def conectar() -> AsyncEngine:
    return create_async_engine(url(), pool_pre_ping=True, hide_parameters=True,
                               connect_args={"connect_timeout": 4, "options": "-c timezone=UTC"})


def conectar_migraciones():
    return create_engine(url(), hide_parameters=True, connect_args={"connect_timeout": 4})
