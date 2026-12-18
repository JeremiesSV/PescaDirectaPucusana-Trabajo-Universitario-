"""Agregar el registro manual de pagos de pedidos entregados."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pagos",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("pedido_id", sa.Uuid(), sa.ForeignKey("pedidos.id"), nullable=False),
        sa.Column("importe", sa.Numeric(24, 2), nullable=False),
        sa.Column("metodo", sa.String(25), nullable=False),
        sa.Column("registrado_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmado_en", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("pedido_id", name="uq_pagos_pedido_id"),
        sa.CheckConstraint("importe > 0", name="ck_pagos_importe"),
        sa.CheckConstraint(
            "metodo IN ('YAPE','PLIN','TRANSFERENCIA_BANCARIA','EFECTIVO_CONTRA_ENTREGA')",
            name="ck_pagos_metodo",
        ),
        sa.CheckConstraint("confirmado_en >= registrado_en", name="ck_pagos_fechas"),
    )


def downgrade() -> None:
    op.drop_table("pagos")
