"""Agregar pedidos, detalles, historial, borradores y destinos referenciales."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "destinos_logisticos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_destinos_logisticos"),
        sa.Column("nombre", sa.String(200), nullable=False),
        sa.Column("zona", sa.String(100), nullable=False),
        sa.Column("latitud", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitud", sa.Numeric(9, 6), nullable=True),
    )
    op.create_table(
        "pedidos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_pedidos"),
        sa.Column(
            "comprador_id",
            sa.Uuid(),
            sa.ForeignKey("usuarios.id", name="fk_pedidos_comprador_id"),
            nullable=False,
        ),
        sa.Column(
            "pescador_id",
            sa.Uuid(),
            sa.ForeignKey("usuarios.id", name="fk_pedidos_pescador_id"),
            nullable=True,
        ),
        sa.Column(
            "destino_id",
            sa.Uuid(),
            sa.ForeignKey("destinos_logisticos.id", name="fk_pedidos_destino_id"),
            nullable=True,
        ),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("fecha_creacion", sa.DateTime(timezone=True), nullable=False),
        sa.Column("costo_flete", sa.Numeric(12, 2), nullable=True),
        sa.CheckConstraint(
            "estado IN ('BORRADOR','PENDIENTE','CONFIRMADO','EN_PREPARACION','EN_TRANSITO','ENTREGADO','RECHAZADO','CANCELADO')",
            name="ck_pedidos_estado",
        ),
        sa.CheckConstraint("costo_flete >= 0", name="ck_pedidos_flete"),
        sa.CheckConstraint(
            "estado = 'BORRADOR' OR (pescador_id IS NOT NULL AND destino_id IS NOT NULL AND costo_flete IS NOT NULL)",
            name="ck_pedidos_envio",
        ),
    )
    op.create_index("ix_pedidos_comprador", "pedidos", ["comprador_id"])
    op.create_index("ix_pedidos_pescador", "pedidos", ["pescador_id"])
    op.create_table(
        "detalles_pedido",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_detalles_pedido"),
        sa.Column(
            "pedido_id",
            sa.Uuid(),
            sa.ForeignKey("pedidos.id", name="fk_detalles_pedido_pedido_id"),
            nullable=False,
        ),
        sa.Column(
            "lote_id",
            sa.Uuid(),
            sa.ForeignKey("lotes_pesca.id", name="fk_detalles_pedido_lote_id"),
            nullable=False,
        ),
        sa.Column("cantidad_kg", sa.Numeric(12, 3), nullable=False),
        sa.Column("precio_unitario", sa.Numeric(12, 2), nullable=False),
        sa.Column("tipo_corte", sa.String(80), nullable=False),
        sa.Column("tipo_empaque", sa.String(80), nullable=False),
        sa.Column("cantidad_hielo_kg", sa.Numeric(12, 3), nullable=False),
        sa.Column("costo_adicional", sa.Numeric(12, 2), nullable=False),
        sa.UniqueConstraint("pedido_id", "lote_id", name="uq_detalles_pedido_lote"),
        sa.CheckConstraint(
            "cantidad_kg > 0 AND precio_unitario > 0 AND cantidad_hielo_kg >= 0 AND costo_adicional >= 0",
            name="ck_detalles_pedido_importes",
        ),
    )
    op.create_table(
        "cambios_borrador",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_cambios_borrador"),
        sa.Column(
            "pedido_id",
            sa.Uuid(),
            sa.ForeignKey("pedidos.id", name="fk_cambios_borrador_pedido_id"),
            nullable=False,
        ),
        sa.Column("orden", sa.BigInteger(), nullable=False),
        sa.Column("contenido", JSONB(), nullable=False),
        sa.Column("fecha", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("pedido_id", "orden", name="uq_cambios_borrador_orden"),
    )
    op.create_table(
        "historial_pedido",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_historial_pedido"),
        sa.Column(
            "pedido_id",
            sa.Uuid(),
            sa.ForeignKey("pedidos.id", name="fk_historial_pedido_pedido_id"),
            nullable=False,
        ),
        sa.Column(
            "usuario_id",
            sa.Uuid(),
            sa.ForeignKey("usuarios.id", name="fk_historial_pedido_usuario_id"),
            nullable=False,
        ),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("fecha", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "estado IN ('BORRADOR','PENDIENTE','CONFIRMADO','EN_PREPARACION','EN_TRANSITO','ENTREGADO','RECHAZADO','CANCELADO')",
            name="ck_historial_pedido_estado",
        ),
    )
    op.create_index(
        "ix_historial_pedido_fecha", "historial_pedido", ["pedido_id", "fecha"]
    )
    op.create_foreign_key(
        "fk_movimientos_inventario_pedido_id",
        "movimientos_inventario",
        "pedidos",
        ["pedido_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_movimientos_inventario_pedido_id",
        "movimientos_inventario",
        type_="foreignkey",
    )
    op.drop_table("historial_pedido")
    op.drop_table("cambios_borrador")
    op.drop_table("detalles_pedido")
    op.drop_table("pedidos")
    op.drop_table("destinos_logisticos")
