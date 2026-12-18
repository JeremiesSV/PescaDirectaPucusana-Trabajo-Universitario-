from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.domain.entities.gestion import Pagina
from app.domain.entities.sesion import Sesion
from app.domain.entities.usuario import RolUsuario, Usuario
from app.domain.errores import CorreoDuplicado
from app.domain.interfaces.auth import (
    AbrirTransaccion,
    RepositorioSesion,
    RepositorioUsuario,
    Transaccion,
)
from app.domain.interfaces.desembarque import RepositorioEspecies, RepositorioTurnos
from app.domain.interfaces.gestion import RepositorioAuditoria, RepositorioEmbarcacion
from app.domain.interfaces.lotes import RepositorioLotes
from app.domain.interfaces.pedidos import RepositorioPedidos
from app.infrastructure.database.modelos import SesionORM, UsuarioORM
from app.infrastructure.repositories.desembarque import EspeciesSQL, TurnosSQL
from app.infrastructure.repositories.gestion import AuditoriaSQL, EmbarcacionesSQL
from app.infrastructure.repositories.logistica import LogisticaSQL
from app.infrastructure.repositories.lotes import LotesSQL
from app.infrastructure.repositories.pagos import PagosSQL
from app.infrastructure.repositories.pedidos import PedidosSQL
from app.infrastructure.repositories.reportes import ReportesSQL


def _usuario(fila: UsuarioORM | None) -> Usuario | None:
    if fila is None:
        return None
    return Usuario(
        fila.id,
        fila.nombre,
        fila.correo,
        fila.password_hash,
        RolUsuario(fila.rol),
        fila.activo,
        fila.telefono,
        fila.fecha_creacion,
        fila.fecha_actualizacion,
    )


def _sesion(fila: SesionORM | None) -> Sesion | None:
    if fila is None:
        return None
    return Sesion(
        fila.id,
        fila.usuario_id,
        fila.refresh_token_hash,
        fila.fecha_creacion,
        fila.fecha_expiracion,
        fila.fecha_revocacion,
        fila.motivo_revocacion,
        fila.agente_usuario,
        tuple(fila.refresh_hashes_usados),
    )


class UsuariosSQL:
    def __init__(self, bd: Session) -> None:
        self.bd = bd

    def por_correo(self, correo: str, *, bloquear: bool = False) -> Usuario | None:
        consulta = select(UsuarioORM).where(UsuarioORM.correo == correo)
        return _usuario(
            self.bd.scalar(consulta.with_for_update() if bloquear else consulta)
        )

    def por_id(self, usuario_id: UUID, *, bloquear: bool = False) -> Usuario | None:
        return _usuario(
            self.bd.get(
                UsuarioORM,
                usuario_id,
                with_for_update=bloquear,
                populate_existing=bloquear,
            )
        )

    def actualizar(self, usuario: Usuario) -> None:
        try:
            self.bd.execute(
                update(UsuarioORM)
                .where(UsuarioORM.id == usuario.id)
                .values(
                    nombre=usuario.nombre,
                    correo=usuario.correo,
                    telefono=usuario.telefono,
                    rol=usuario.rol.value,
                    activo=usuario.activo,
                    fecha_actualizacion=usuario.fecha_actualizacion,
                )
            )
        except IntegrityError as error:
            if (
                getattr(error.orig.diag, "constraint_name", None)
                == "uq_usuarios_correo"
            ):
                raise CorreoDuplicado from error
            raise

    def listar(
        self,
        busqueda: str,
        rol: RolUsuario | None,
        activo: bool | None,
        pagina: int,
        tamano: int,
    ) -> Pagina[Usuario]:
        consulta = select(UsuarioORM)
        if busqueda:
            consulta = consulta.where(
                or_(
                    UsuarioORM.nombre.icontains(busqueda, autoescape=True),
                    UsuarioORM.correo.icontains(busqueda, autoescape=True),
                )
            )
        if rol is not None:
            consulta = consulta.where(UsuarioORM.rol == rol.value)
        if activo is not None:
            consulta = consulta.where(UsuarioORM.activo == activo)
        total = (
            self.bd.scalar(select(func.count()).select_from(consulta.subquery())) or 0
        )
        filas = self.bd.scalars(
            consulta.order_by(UsuarioORM.nombre, UsuarioORM.id)
            .offset((pagina - 1) * tamano)
            .limit(tamano)
        )
        usuarios = [
            usuario for fila in filas if (usuario := _usuario(fila)) is not None
        ]
        return Pagina(usuarios, total, pagina, tamano)

    def insertar(self, usuario: Usuario) -> bool:
        consulta = (
            insert(UsuarioORM)
            .values(
                id=usuario.id,
                nombre=usuario.nombre,
                correo=usuario.correo,
                password_hash=usuario.password_hash,
                rol=usuario.rol.value,
                activo=usuario.activo,
                telefono=usuario.telefono,
                fecha_creacion=usuario.fecha_creacion,
                fecha_actualizacion=usuario.fecha_actualizacion,
            )
            .on_conflict_do_nothing(constraint="uq_usuarios_correo")
            .returning(UsuarioORM.id)
        )
        return self.bd.scalar(consulta) is not None

    def rehashear(self, usuario: Usuario, hash_nuevo: str, ahora: datetime) -> None:
        self.bd.execute(
            update(UsuarioORM)
            .where(
                UsuarioORM.id == usuario.id,
                UsuarioORM.password_hash == usuario.password_hash,
            )
            .values(password_hash=hash_nuevo, fecha_actualizacion=ahora)
        )

    def conteos(self) -> list[tuple[str, bool, int]]:
        consulta = select(UsuarioORM.rol, UsuarioORM.activo, func.count()).group_by(
            UsuarioORM.rol, UsuarioORM.activo
        )
        return [
            (rol, activo, cantidad)
            for rol, activo, cantidad in self.bd.execute(consulta)
        ]


class SesionesSQL:
    def __init__(self, bd: Session) -> None:
        self.bd = bd

    def revocar_usuario(self, usuario_id: UUID, ahora: datetime, motivo: str) -> None:
        self.bd.execute(
            update(SesionORM)
            .where(
                SesionORM.usuario_id == usuario_id,
                SesionORM.fecha_revocacion.is_(None),
            )
            .values(fecha_revocacion=ahora, motivo_revocacion=motivo)
        )

    def insertar(self, sesion: Sesion) -> None:
        self.bd.add(
            SesionORM(
                id=sesion.id,
                usuario_id=sesion.usuario_id,
                refresh_token_hash=sesion.refresh_token_hash,
                fecha_creacion=sesion.fecha_creacion,
                fecha_expiracion=sesion.fecha_expiracion,
                agente_usuario=sesion.agente_usuario,
            )
        )

    def por_id(self, sesion_id: UUID, *, bloquear: bool = False) -> Sesion | None:
        return _sesion(self.bd.get(SesionORM, sesion_id, with_for_update=bloquear))

    def por_refresh(self, hash_token: str) -> Sesion | None:
        consulta = (
            select(SesionORM)
            .where(
                or_(
                    SesionORM.refresh_token_hash == hash_token,
                    SesionORM.refresh_hashes_usados.contains([hash_token]),
                )
            )
            .with_for_update()
        )
        return _sesion(self.bd.scalars(consulta).one_or_none())

    def actualizar(self, sesion: Sesion) -> None:
        self.bd.execute(
            update(SesionORM)
            .where(SesionORM.id == sesion.id)
            .values(
                refresh_token_hash=sesion.refresh_token_hash,
                refresh_hashes_usados=list(sesion.refresh_hashes_usados),
                fecha_revocacion=sesion.fecha_revocacion,
                motivo_revocacion=sesion.motivo_revocacion,
            )
        )


class TransaccionSQL:
    def __init__(self, bd: Session) -> None:
        self.usuarios: RepositorioUsuario = UsuariosSQL(bd)
        self.sesiones: RepositorioSesion = SesionesSQL(bd)
        self.embarcaciones: RepositorioEmbarcacion = EmbarcacionesSQL(bd)
        self.auditoria: RepositorioAuditoria = AuditoriaSQL(bd)
        self.turnos: RepositorioTurnos = TurnosSQL(bd)
        self.especies: RepositorioEspecies = EspeciesSQL(bd)
        self.lotes: RepositorioLotes = LotesSQL(bd)
        self.pedidos: RepositorioPedidos = PedidosSQL(bd)
        self.logistica = LogisticaSQL(bd)
        self.pagos = PagosSQL(bd)
        self.reportes = ReportesSQL(bd)


def preparar_transacciones(sesiones: sessionmaker[Session]) -> AbrirTransaccion:
    @contextmanager
    def abrir() -> Iterator[Transaccion]:
        with sesiones.begin() as bd:
            yield TransaccionSQL(bd)

    return abrir
