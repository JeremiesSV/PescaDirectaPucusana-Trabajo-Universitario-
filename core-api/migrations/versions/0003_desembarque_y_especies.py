"""Agregar ciclos de desembarque, especies y restricciones."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "turnos_desembarque",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("embarcacion_id", sa.Uuid(), nullable=False),
        sa.Column("orden", sa.BigInteger(), nullable=False),
        sa.Column("estado", sa.String(25), nullable=False),
        sa.Column("fecha_solicitud", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fecha_inicio", sa.DateTime(timezone=True)),
        sa.Column("fecha_fin", sa.DateTime(timezone=True)),
        sa.PrimaryKeyConstraint("id", name="pk_turnos_desembarque"),
        sa.ForeignKeyConstraint(
            ["embarcacion_id"],
            ["embarcaciones.id"],
            name="fk_turnos_desembarque_embarcacion_id",
        ),
        sa.UniqueConstraint("orden", name="uq_turnos_desembarque_orden"),
        sa.CheckConstraint(
            "estado IN ('EN_ESPERA','ATRACADA','DESEMBARCANDO','DESEMBARQUE_FINALIZADO','DESPACHADA')",
            name="ck_turnos_desembarque_estado",
        ),
    )
    op.create_index(
        "uq_turnos_embarcacion_activa",
        "turnos_desembarque",
        ["embarcacion_id"],
        unique=True,
        postgresql_where=sa.text("estado <> 'DESPACHADA'"),
    )
    op.create_index(
        "ix_turnos_embarcacion_historial",
        "turnos_desembarque",
        ["embarcacion_id", "fecha_solicitud", "id"],
    )
    op.create_index("ix_turnos_estado_orden", "turnos_desembarque", ["estado", "orden"])
    op.create_table(
        "especies",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nombre", sa.String(120), nullable=False),
        sa.Column("categoria", sa.String(120), nullable=False),
        sa.Column("activa", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_especies"),
    )
    op.create_index(
        "uq_especies_nombre_ci", "especies", [sa.text("lower(nombre)")], unique=True
    )
    op.create_table(
        "restricciones_especie",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("especie_id", sa.Uuid(), nullable=False),
        sa.Column("fecha_inicio", sa.Date(), nullable=False),
        sa.Column("fecha_fin", sa.Date(), nullable=False),
        sa.Column("motivo", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_restricciones_especie"),
        sa.ForeignKeyConstraint(
            ["especie_id"], ["especies.id"], name="fk_restricciones_especie_especie_id"
        ),
        sa.CheckConstraint(
            "fecha_inicio <= fecha_fin", name="ck_restricciones_especie_periodo"
        ),
    )
    op.create_index(
        "ix_restricciones_especie_vigencia",
        "restricciones_especie",
        ["especie_id", "fecha_inicio", "fecha_fin"],
    )


def downgrade() -> None:
    op.drop_table("restricciones_especie")
    op.drop_table("especies")
    op.drop_table("turnos_desembarque")
