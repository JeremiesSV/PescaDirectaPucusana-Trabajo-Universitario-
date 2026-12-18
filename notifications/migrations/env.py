from alembic import context

from servicio.base import conectar_migraciones

motor = conectar_migraciones()
try:
    with motor.connect() as conexion:
        context.configure(connection=conexion)
        with context.begin_transaction():
            context.run_migrations()
finally:
    motor.dispose()
