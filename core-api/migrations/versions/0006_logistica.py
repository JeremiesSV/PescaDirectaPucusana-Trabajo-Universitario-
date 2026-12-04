"""Agregar aristas, rutas referenciales y despachos."""

from uuid import UUID

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "aristas_logisticas",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "origen_id",
            sa.Uuid(),
            sa.ForeignKey("destinos_logisticos.id"),
            nullable=False,
        ),
        sa.Column(
            "destino_id",
            sa.Uuid(),
            sa.ForeignKey("destinos_logisticos.id"),
            nullable=False,
        ),
        sa.Column("distancia_km", sa.Numeric(12, 3), nullable=False),
        sa.UniqueConstraint("origen_id", "destino_id", name="uq_aristas_extremos"),
        sa.CheckConstraint(
            "origen_id < destino_id AND distancia_km >= 0", name="ck_aristas_conexion"
        ),
    )
    op.create_table(
        "rutas_distribucion",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "origen_id",
            sa.Uuid(),
            sa.ForeignKey("destinos_logisticos.id"),
            nullable=False,
        ),
        sa.Column(
            "destino_id",
            sa.Uuid(),
            sa.ForeignKey("destinos_logisticos.id"),
            nullable=False,
        ),
        sa.Column("nodos", JSONB(), nullable=False),
        sa.Column("distancia_km", sa.Numeric(12, 3), nullable=False),
        sa.CheckConstraint("distancia_km >= 0", name="ck_rutas_distancia"),
    )
    op.create_table(
        "despachos",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "pedido_id",
            sa.Uuid(),
            sa.ForeignKey("pedidos.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "ruta_id", sa.Uuid(), sa.ForeignKey("rutas_distribucion.id"), nullable=False
        ),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("fecha_salida", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fecha_entrega", sa.DateTime(timezone=True)),
        sa.CheckConstraint(
            "(estado = 'EN_TRANSITO' AND fecha_entrega IS NULL) OR "
            "(estado = 'ENTREGADO' AND fecha_entrega >= fecha_salida AND fecha_entrega IS NOT NULL)",
            name="ck_despachos_estado_fechas",
        ),
    )

    # Puntos de referencia y distancias de demostración del entorno local.
    nodos = sa.table(
        "destinos_logisticos",
        sa.column("id", sa.Uuid()),
        sa.column("nombre"),
        sa.column("zona"),
        sa.column("latitud"),
        sa.column("longitud"),
    )
    aristas = sa.table(
        "aristas_logisticas",
        sa.column("id", sa.Uuid()),
        sa.column("origen_id", sa.Uuid()),
        sa.column("destino_id", sa.Uuid()),
        sa.column("distancia_km"),
    )
    ids = [UUID(f"79000000-0000-4000-8000-{i:012d}") for i in range(1, 5)]
    op.bulk_insert(
        nodos,
        [
            dict(id=id, nombre=nombre, zona=zona, latitud=lat, longitud=lon)
            for id, (nombre, zona, lat, lon) in zip(
                ids,
                [
                    ("DPA de Pucusana", "Origen", -12.478, -76.795),
                    ("Enlace Panamericana Sur", "Intermedia", -12.341, -76.859),
                    ("Punto referencial Lima Sur", "Lima Sur", -12.208, -76.936),
                    ("Punto referencial Lima Centro", "Lima Centro", -12.047, -77.031),
                ],
                strict=True,
            )
        ],
    )
    op.bulk_insert(
        aristas,
        [
            dict(
                id=UUID(f"79100000-0000-4000-8000-{i:012d}"),
                origen_id=ids[a],
                destino_id=ids[b],
                distancia_km=km,
            )
            for i, (a, b, km) in enumerate(
                [(0, 1, 18), (1, 2, 20), (2, 3, 24), (1, 3, 49)], 1
            )
        ],
    )


def downgrade() -> None:
    op.drop_table("despachos")
    op.drop_table("rutas_distribucion")
    op.drop_table("aristas_logisticas")
    nodos = sa.table("destinos_logisticos", sa.column("id", sa.Uuid()))
    ids = [UUID(f"79000000-0000-4000-8000-{i:012d}") for i in range(1, 5)]
    op.get_bind().execute(nodos.delete().where(nodos.c.id.in_(ids)))
