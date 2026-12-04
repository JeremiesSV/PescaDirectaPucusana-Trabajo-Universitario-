"""Crear usuarios y sesiones de autenticación."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nombre", sa.String(120), nullable=False),
        sa.Column("correo", sa.String(254), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("rol", sa.String(20), nullable=False),
        sa.Column("activo", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("telefono", sa.String(20)),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "fecha_actualizacion",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_usuarios"),
        sa.UniqueConstraint("correo", name="uq_usuarios_correo"),
        sa.CheckConstraint(
            "correo = lower(correo)", name="ck_usuarios_correo_minusculas"
        ),
        sa.CheckConstraint(
            "rol IN ('PESCADOR','RESTAURANTE','ADMINISTRADOR')", name="ck_usuarios_rol"
        ),
    )
    op.create_table(
        "sesiones",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("refresh_token_hash", sa.CHAR(64), nullable=False),
        sa.Column("fecha_creacion", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fecha_expiracion", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fecha_revocacion", sa.DateTime(timezone=True)),
        sa.Column("motivo_revocacion", sa.String(40)),
        sa.Column("agente_usuario", sa.String(255)),
        sa.Column(
            "refresh_hashes_usados",
            JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_sesiones"),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], name="fk_sesiones_usuario_id"
        ),
        sa.UniqueConstraint(
            "refresh_token_hash", name="uq_sesiones_refresh_token_hash"
        ),
        sa.CheckConstraint(
            "motivo_revocacion IN ('CIERRE_SESION','ROTACION_REUTILIZADA',"
            "'CUENTA_DESACTIVADA','CAMBIO_ROL','ADMIN')",
            name="ck_sesiones_motivo_revocacion",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(refresh_hashes_usados) = 'array'",
            name="ck_sesiones_refresh_hashes_array",
        ),
    )
    op.create_index("ix_sesiones_usuario_id", "sesiones", ["usuario_id"])
    op.create_index("ix_sesiones_fecha_expiracion", "sesiones", ["fecha_expiracion"])


def downgrade() -> None:
    op.drop_table("sesiones")
    op.drop_table("usuarios")
