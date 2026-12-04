from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.modelos import Base


class AristaORM(Base):
    __tablename__ = "aristas_logisticas"
    __table_args__ = (
        UniqueConstraint("origen_id", "destino_id", name="uq_aristas_extremos"),
        CheckConstraint(
            "origen_id < destino_id AND distancia_km >= 0", name="ck_aristas_conexion"
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    origen_id: Mapped[UUID] = mapped_column(ForeignKey("destinos_logisticos.id"))
    destino_id: Mapped[UUID] = mapped_column(ForeignKey("destinos_logisticos.id"))
    distancia_km: Mapped[Decimal] = mapped_column(Numeric(12, 3))


class RutaORM(Base):
    __tablename__ = "rutas_distribucion"
    __table_args__ = (CheckConstraint("distancia_km >= 0", name="ck_rutas_distancia"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    origen_id: Mapped[UUID] = mapped_column(ForeignKey("destinos_logisticos.id"))
    destino_id: Mapped[UUID] = mapped_column(ForeignKey("destinos_logisticos.id"))
    nodos: Mapped[list[dict[str, str]]] = mapped_column(JSONB)
    distancia_km: Mapped[Decimal] = mapped_column(Numeric(12, 3))


class DespachoORM(Base):
    __tablename__ = "despachos"
    __table_args__ = (
        CheckConstraint(
            "(estado = 'EN_TRANSITO' AND fecha_entrega IS NULL) OR "
            "(estado = 'ENTREGADO' AND fecha_entrega >= fecha_salida AND fecha_entrega IS NOT NULL)",
            name="ck_despachos_estado_fechas",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    pedido_id: Mapped[UUID] = mapped_column(ForeignKey("pedidos.id"), unique=True)
    ruta_id: Mapped[UUID] = mapped_column(ForeignKey("rutas_distribucion.id"))
    estado: Mapped[str] = mapped_column(String(20))
    fecha_salida: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fecha_entrega: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
