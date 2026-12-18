from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CHAR,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
        }
    )


class UsuarioORM(Base):
    __tablename__ = "usuarios"
    __table_args__ = (
        UniqueConstraint("correo", name="uq_usuarios_correo"),
        CheckConstraint("correo = lower(correo)", name="ck_usuarios_correo_minusculas"),
        CheckConstraint(
            "rol IN ('PESCADOR','RESTAURANTE','ADMINISTRADOR')", name="ck_usuarios_rol"
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    correo: Mapped[str] = mapped_column(String(254))
    password_hash: Mapped[str] = mapped_column(String())
    rol: Mapped[str] = mapped_column(String(20))
    activo: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    telefono: Mapped[str | None] = mapped_column(String(20))
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    fecha_actualizacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class EmbarcacionORM(Base):
    __tablename__ = "embarcaciones"
    __table_args__ = (
        UniqueConstraint("matricula", name="uq_embarcaciones_matricula"),
        Index("ix_embarcaciones_pescador_id", "pescador_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    pescador_id: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    nombre: Mapped[str] = mapped_column(String(120))
    matricula: Mapped[str] = mapped_column(String(40))


class RegistroAuditoriaORM(Base):
    __tablename__ = "registros_auditoria"
    __table_args__ = (Index("ix_registros_auditoria_fecha", "fecha"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    accion: Mapped[str] = mapped_column(String(40))
    tipo_entidad: Mapped[str] = mapped_column(String(40))
    entidad_id: Mapped[UUID]
    descripcion: Mapped[str] = mapped_column(Text)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SesionORM(Base):
    __tablename__ = "sesiones"
    __table_args__ = (
        UniqueConstraint("refresh_token_hash", name="uq_sesiones_refresh_token_hash"),
        CheckConstraint(
            "motivo_revocacion IN ('CIERRE_SESION','ROTACION_REUTILIZADA',"
            "'CUENTA_DESACTIVADA','CAMBIO_ROL','ADMIN')",
            name="ck_sesiones_motivo_revocacion",
        ),
        CheckConstraint(
            "jsonb_typeof(refresh_hashes_usados) = 'array'",
            name="ck_sesiones_refresh_hashes_array",
        ),
        Index("ix_sesiones_usuario_id", "usuario_id"),
        Index("ix_sesiones_fecha_expiracion", "fecha_expiracion"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    refresh_token_hash: Mapped[str] = mapped_column(CHAR(64))
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fecha_expiracion: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fecha_revocacion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    motivo_revocacion: Mapped[str | None] = mapped_column(String(40))
    agente_usuario: Mapped[str | None] = mapped_column(String(255))
    refresh_hashes_usados: Mapped[list[str]] = mapped_column(
        JSONB, server_default=text("'[]'::jsonb")
    )


class TurnoORM(Base):
    __tablename__ = "turnos_desembarque"
    __table_args__ = (
        UniqueConstraint("orden", name="uq_turnos_desembarque_orden"),
        CheckConstraint(
            "estado IN ('EN_ESPERA','ATRACADA','DESEMBARCANDO','DESEMBARQUE_FINALIZADO','DESPACHADA')",
            name="ck_turnos_desembarque_estado",
        ),
        Index(
            "uq_turnos_embarcacion_activa",
            "embarcacion_id",
            unique=True,
            postgresql_where=text("estado <> 'DESPACHADA'"),
        ),
        Index(
            "ix_turnos_embarcacion_historial", "embarcacion_id", "fecha_solicitud", "id"
        ),
        Index("ix_turnos_estado_orden", "estado", "orden"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    embarcacion_id: Mapped[UUID] = mapped_column(ForeignKey("embarcaciones.id"))
    orden: Mapped[int] = mapped_column(BigInteger)
    estado: Mapped[str] = mapped_column(String(25))
    fecha_solicitud: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fecha_inicio: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fecha_fin: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class EspecieORM(Base):
    __tablename__ = "especies"
    __table_args__ = (
        Index("uq_especies_nombre_ci", text("lower(nombre)"), unique=True),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    categoria: Mapped[str] = mapped_column(String(120))
    activa: Mapped[bool]


class RestriccionEspecieORM(Base):
    __tablename__ = "restricciones_especie"
    __table_args__ = (
        CheckConstraint(
            "fecha_inicio <= fecha_fin", name="ck_restricciones_especie_periodo"
        ),
        Index(
            "ix_restricciones_especie_vigencia",
            "especie_id",
            "fecha_inicio",
            "fecha_fin",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    especie_id: Mapped[UUID] = mapped_column(ForeignKey("especies.id"))
    fecha_inicio: Mapped[date]
    fecha_fin: Mapped[date]
    motivo: Mapped[str] = mapped_column(Text)


class LoteORM(Base):
    __tablename__ = "lotes_pesca"
    __table_args__ = (
        CheckConstraint(
            "peso_inicial_kg > 0 AND precio_kg > 0", name="ck_lotes_valores"
        ),
        CheckConstraint(
            "estado IN ('REGISTRADO','PUBLICADO','AGOTADO','RETIRADO')",
            name="ck_lotes_estado",
        ),
        Index("ix_lotes_pescador_fecha", "pescador_id", "fecha_registro"),
        Index("ix_lotes_estado_precio", "estado", "precio_kg"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    desembarque_id: Mapped[UUID] = mapped_column(ForeignKey("turnos_desembarque.id"))
    especie_id: Mapped[UUID] = mapped_column(ForeignKey("especies.id"))
    pescador_id: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    peso_inicial_kg: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    precio_kg: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    estado: Mapped[str] = mapped_column(String(20))
    fecha_registro: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InventarioORM(Base):
    __tablename__ = "inventarios"
    __table_args__ = (
        UniqueConstraint("lote_id", name="uq_inventarios_lote_id"),
        CheckConstraint(
            "cantidad_fisica >= 0 AND cantidad_comprometida >= 0 AND cantidad_comprometida <= cantidad_fisica",
            name="ck_inventarios_cantidades",
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    lote_id: Mapped[UUID] = mapped_column(ForeignKey("lotes_pesca.id"))
    cantidad_fisica: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    cantidad_comprometida: Mapped[Decimal] = mapped_column(Numeric(12, 3))


class MovimientoInventarioORM(Base):
    __tablename__ = "movimientos_inventario"
    __table_args__ = (
        CheckConstraint("cantidad > 0", name="ck_movimientos_cantidad"),
        Index("ix_movimientos_inventario_fecha", "inventario_id", "fecha"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    inventario_id: Mapped[UUID] = mapped_column(ForeignKey("inventarios.id"))
    pedido_id: Mapped[UUID | None] = mapped_column(ForeignKey("pedidos.id"))
    tipo: Mapped[str] = mapped_column(String(40))
    cantidad: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class RegistroOutboxORM(Base):
    __tablename__ = "registros_outbox"
    __table_args__ = (
        UniqueConstraint("evento_id", name="uq_registros_outbox_evento_id"),
        CheckConstraint("intentos >= 0", name="ck_registros_outbox_intentos"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    evento_id: Mapped[UUID]
    contenido: Mapped[dict[str, object]] = mapped_column(JSONB)
    publicado: Mapped[bool] = mapped_column(server_default=text("false"))
    intentos: Mapped[int] = mapped_column(server_default=text("0"))


class DestinoORM(Base):
    __tablename__ = "destinos_logisticos"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(200))
    zona: Mapped[str] = mapped_column(String(100))
    latitud: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitud: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))


class PedidoORM(Base):
    __tablename__ = "pedidos"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('BORRADOR','PENDIENTE','CONFIRMADO','EN_PREPARACION','EN_TRANSITO','ENTREGADO','RECHAZADO','CANCELADO')",
            name="ck_pedidos_estado",
        ),
        CheckConstraint("costo_flete >= 0", name="ck_pedidos_flete"),
        CheckConstraint(
            "estado = 'BORRADOR' OR (pescador_id IS NOT NULL AND destino_id IS NOT NULL AND costo_flete IS NOT NULL)",
            name="ck_pedidos_envio",
        ),
        Index("ix_pedidos_comprador", "comprador_id"),
        Index("ix_pedidos_pescador", "pescador_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    comprador_id: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    pescador_id: Mapped[UUID | None] = mapped_column(ForeignKey("usuarios.id"))
    destino_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("destinos_logisticos.id")
    )
    estado: Mapped[str] = mapped_column(String(20))
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    costo_flete: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))


class DetallePedidoORM(Base):
    __tablename__ = "detalles_pedido"
    __table_args__ = (
        UniqueConstraint("pedido_id", "lote_id", name="uq_detalles_pedido_lote"),
        CheckConstraint(
            "cantidad_kg > 0 AND precio_unitario > 0 AND cantidad_hielo_kg >= 0 AND costo_adicional >= 0",
            name="ck_detalles_pedido_importes",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    pedido_id: Mapped[UUID] = mapped_column(ForeignKey("pedidos.id"))
    lote_id: Mapped[UUID] = mapped_column(ForeignKey("lotes_pesca.id"))
    cantidad_kg: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    precio_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    tipo_corte: Mapped[str] = mapped_column(String(80))
    tipo_empaque: Mapped[str] = mapped_column(String(80))
    cantidad_hielo_kg: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    costo_adicional: Mapped[Decimal] = mapped_column(Numeric(12, 2))


class CambioBorradorORM(Base):
    __tablename__ = "cambios_borrador"
    __table_args__ = (
        UniqueConstraint("pedido_id", "orden", name="uq_cambios_borrador_orden"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    pedido_id: Mapped[UUID] = mapped_column(ForeignKey("pedidos.id"))
    orden: Mapped[int] = mapped_column(BigInteger())
    contenido: Mapped[dict[str, object]] = mapped_column(JSONB())
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PagoORM(Base):
    __tablename__ = "pagos"
    __table_args__ = (
        UniqueConstraint("pedido_id", name="uq_pagos_pedido_id"),
        CheckConstraint("importe > 0", name="ck_pagos_importe"),
        CheckConstraint(
            "metodo IN ('YAPE','PLIN','TRANSFERENCIA_BANCARIA','EFECTIVO_CONTRA_ENTREGA')",
            name="ck_pagos_metodo",
        ),
        CheckConstraint("confirmado_en >= registrado_en", name="ck_pagos_fechas"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    pedido_id: Mapped[UUID] = mapped_column(ForeignKey("pedidos.id"))
    importe: Mapped[Decimal] = mapped_column(Numeric(24, 2))
    metodo: Mapped[str] = mapped_column(String(25))
    registrado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    confirmado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class HistorialPedidoORM(Base):
    __tablename__ = "historial_pedido"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('BORRADOR','PENDIENTE','CONFIRMADO','EN_PREPARACION','EN_TRANSITO','ENTREGADO','RECHAZADO','CANCELADO')",
            name="ck_historial_pedido_estado",
        ),
        Index("ix_historial_pedido_fecha", "pedido_id", "fecha"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    pedido_id: Mapped[UUID] = mapped_column(ForeignKey("pedidos.id"))
    usuario_id: Mapped[UUID] = mapped_column(ForeignKey("usuarios.id"))
    estado: Mapped[str] = mapped_column(String(20))
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True))
