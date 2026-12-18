from alembic import context
from sqlalchemy.engine import Connection

from app.config import obtener_configuracion
from app.infrastructure.database.conexion import crear_motor
from app.infrastructure.database.modelos import Base


def migrar(conexion: Connection) -> None:
    context.configure(connection=conexion, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    context.configure(
        dialect_name="postgresql", target_metadata=Base.metadata, literal_binds=True
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    externa = context.config.attributes.get("connection")
    if externa is not None:
        migrar(externa)
    else:
        motor = crear_motor(obtener_configuracion().url_bd)
        try:
            with motor.connect() as conexion:
                migrar(conexion)
        finally:
            motor.dispose()
