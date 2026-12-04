"""Crear el registro independiente de notificaciones y suscripciones."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "suscripciones",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("especie_id", sa.Uuid(), nullable=False),
        sa.Column("activa", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_suscripciones"),
        sa.UniqueConstraint("usuario_id", "especie_id", name="uq_suscripciones_usuario_especie"),
    )
    op.create_index("ix_suscripciones_especie_activa", "suscripciones", ["especie_id", "activa"])
    op.create_table(
        "eventos_procesados",
        sa.Column("evento_id", sa.Uuid(), nullable=False),
        sa.Column("fecha_procesamiento", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("evento_id", name="pk_eventos_procesados"),
    )
    op.create_table(
        "notificaciones",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("evento_id", sa.Uuid(), nullable=False),
        sa.Column("titulo", sa.String(120), nullable=False),
        sa.Column("mensaje", sa.Text(), nullable=False),
        sa.Column("leida", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("fecha", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_notificaciones"),
        sa.ForeignKeyConstraint(["evento_id"], ["eventos_procesados.evento_id"], name="fk_notificaciones_evento"),
        sa.UniqueConstraint("usuario_id", "evento_id", name="uq_notificaciones_usuario_evento"),
    )
    op.create_index("ix_notificaciones_usuario_fecha", "notificaciones", ["usuario_id", "fecha"])
    op.create_index("ix_notificaciones_usuario_leida", "notificaciones", ["usuario_id", "leida"])


def downgrade() -> None:
    op.drop_table("notificaciones")
    op.drop_table("eventos_procesados")
    op.drop_table("suscripciones")
