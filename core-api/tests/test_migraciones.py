from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect, text


def test_migracion_reversible(motor: Engine) -> None:
    with motor.connect() as conexion, conexion.begin() as tx:
        alembic = Config("alembic.ini", attributes={"connection": conexion})
        command.downgrade(alembic, "base")
        assert not inspect(conexion).has_table("usuarios")
        assert not inspect(conexion).has_table("sesiones")
        command.upgrade(alembic, "0001")
        conexion.execute(
            text(
                "INSERT INTO usuarios (id, nombre, correo, password_hash, rol) VALUES "
                "('10000000-0000-0000-0000-000000000000', 'Existente', 'existente@example.org', 'fixture', 'PESCADOR')"
            )
        )
        command.upgrade(alembic, "0002")
        conexion.execute(
            text(
                "INSERT INTO embarcaciones (id, pescador_id, nombre, matricula) VALUES "
                "('20000000-0000-0000-0000-000000000000', '10000000-0000-0000-0000-000000000000', 'Existente', 'QA-0002')"
            )
        )
        command.upgrade(alembic, "head")
        assert inspect(conexion).has_table("turnos_desembarque")
        assert inspect(conexion).has_table("especies")
        assert inspect(conexion).has_table("restricciones_especie")
        assert (
            conexion.execute(text("SELECT count(*) FROM embarcaciones")).scalar_one()
            == 1
        )
        assert inspect(conexion).has_table("embarcaciones")
        assert inspect(conexion).has_table("registros_auditoria")
        assert all(
            inspect(conexion).has_table(tabla)
            for tabla in ("aristas_logisticas", "rutas_distribucion", "despachos")
        )
        assert conexion.execute(text("SELECT count(*) FROM usuarios")).scalar_one() == 1
        command.check(alembic)
        assert (
            conexion.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
            == "0006"
        )
        assert {i["name"] for i in inspect(conexion).get_indexes("sesiones")} >= {
            "ix_sesiones_usuario_id",
            "ix_sesiones_fecha_expiracion",
        }
        command.downgrade(alembic, "0002")
        assert not inspect(conexion).has_table("turnos_desembarque")
        assert not inspect(conexion).has_table("especies")
        assert not inspect(conexion).has_table("restricciones_especie")
        assert (
            conexion.execute(text("SELECT count(*) FROM embarcaciones")).scalar_one()
            == 1
        )
        command.downgrade(alembic, "0001")
        assert not inspect(conexion).has_table("embarcaciones")
        assert not inspect(conexion).has_table("registros_auditoria")
        assert conexion.execute(text("SELECT count(*) FROM usuarios")).scalar_one() == 1
        tx.rollback()
