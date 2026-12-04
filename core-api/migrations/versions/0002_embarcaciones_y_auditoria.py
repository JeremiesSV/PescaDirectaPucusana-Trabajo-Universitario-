"""Agregar embarcaciones y registros de auditoría."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "embarcaciones",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("pescador_id", sa.Uuid(), nullable=False),
        sa.Column("nombre", sa.String(120), nullable=False),
        sa.Column("matricula", sa.String(40), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_embarcaciones"),
        sa.ForeignKeyConstraint(
            ["pescador_id"], ["usuarios.id"], name="fk_embarcaciones_pescador_id"
        ),
        sa.UniqueConstraint("matricula", name="uq_embarcaciones_matricula"),
    )
    op.create_index("ix_embarcaciones_pescador_id", "embarcaciones", ["pescador_id"])
    op.create_table(
        "registros_auditoria",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("accion", sa.String(40), nullable=False),
        sa.Column("tipo_entidad", sa.String(40), nullable=False),
        sa.Column("entidad_id", sa.Uuid(), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("fecha", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_registros_auditoria"),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], name="fk_registros_auditoria_usuario_id"
        ),
    )
    op.create_index("ix_registros_auditoria_fecha", "registros_auditoria", ["fecha"])


def downgrade() -> None:
    op.drop_table("registros_auditoria")
    op.drop_table("embarcaciones")
