"""Persistir lotes, existencias, movimientos y eventos pendientes."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lotes_pesca",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "desembarque_id",
            sa.Uuid(),
            sa.ForeignKey(
                "turnos_desembarque.id", name="fk_lotes_pesca_desembarque_id"
            ),
            nullable=False,
        ),
        sa.Column(
            "especie_id",
            sa.Uuid(),
            sa.ForeignKey("especies.id", name="fk_lotes_pesca_especie_id"),
            nullable=False,
        ),
        sa.Column(
            "pescador_id",
            sa.Uuid(),
            sa.ForeignKey("usuarios.id", name="fk_lotes_pesca_pescador_id"),
            nullable=False,
        ),
        sa.Column("peso_inicial_kg", sa.Numeric(12, 3), nullable=False),
        sa.Column("precio_kg", sa.Numeric(12, 2), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("fecha_registro", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "peso_inicial_kg > 0 AND precio_kg > 0", name="ck_lotes_valores"
        ),
        sa.CheckConstraint(
            "estado IN ('REGISTRADO','PUBLICADO','AGOTADO','RETIRADO')",
            name="ck_lotes_estado",
        ),
    )
    op.create_index(
        "ix_lotes_pescador_fecha", "lotes_pesca", ["pescador_id", "fecha_registro"]
    )
    op.create_index("ix_lotes_estado_precio", "lotes_pesca", ["estado", "precio_kg"])
    op.create_table(
        "inventarios",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "lote_id",
            sa.Uuid(),
            sa.ForeignKey("lotes_pesca.id", name="fk_inventarios_lote_id"),
            nullable=False,
        ),
        sa.Column("cantidad_fisica", sa.Numeric(12, 3), nullable=False),
        sa.Column("cantidad_comprometida", sa.Numeric(12, 3), nullable=False),
        sa.UniqueConstraint("lote_id", name="uq_inventarios_lote_id"),
        sa.CheckConstraint(
            "cantidad_fisica >= 0 AND cantidad_comprometida >= 0 AND cantidad_comprometida <= cantidad_fisica",
            name="ck_inventarios_cantidades",
        ),
    )
    op.create_table(
        "movimientos_inventario",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "inventario_id",
            sa.Uuid(),
            sa.ForeignKey(
                "inventarios.id", name="fk_movimientos_inventario_inventario_id"
            ),
            nullable=False,
        ),
        sa.Column("pedido_id", sa.Uuid()),
        sa.Column("tipo", sa.String(40), nullable=False),
        sa.Column("cantidad", sa.Numeric(12, 3), nullable=False),
        sa.Column("fecha", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("cantidad > 0", name="ck_movimientos_cantidad"),
    )
    op.create_index(
        "ix_movimientos_inventario_fecha",
        "movimientos_inventario",
        ["inventario_id", "fecha"],
    )
    op.create_table(
        "registros_outbox",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("evento_id", sa.Uuid(), nullable=False),
        sa.Column("contenido", JSONB(), nullable=False),
        sa.Column("publicado", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column(
            "intentos", sa.Integer(), server_default=sa.text("0"), nullable=False
        ),
        sa.UniqueConstraint("evento_id", name="uq_registros_outbox_evento_id"),
        sa.CheckConstraint("intentos >= 0", name="ck_registros_outbox_intentos"),
    )


def downgrade() -> None:
    op.drop_table("registros_outbox")
    op.drop_table("movimientos_inventario")
    op.drop_table("inventarios")
    op.drop_table("lotes_pesca")
