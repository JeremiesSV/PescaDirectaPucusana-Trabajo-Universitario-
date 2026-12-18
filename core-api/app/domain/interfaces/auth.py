from contextlib import AbstractContextManager
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.domain.entities.gestion import Pagina
from app.domain.entities.sesion import Sesion
from app.domain.entities.usuario import RolUsuario, Usuario
from app.domain.interfaces.desembarque import RepositorioEspecies, RepositorioTurnos
from app.domain.interfaces.gestion import RepositorioAuditoria, RepositorioEmbarcacion
from app.domain.interfaces.logistica import RepositorioLogistica
from app.domain.interfaces.lotes import RepositorioLotes
from app.domain.interfaces.pagos import RepositorioPagos
from app.domain.interfaces.pedidos import RepositorioPedidos
from app.domain.interfaces.reportes import RepositorioReportes


class RepositorioUsuario(Protocol):
    def por_correo(self, correo: str, *, bloquear: bool = False) -> Usuario | None: ...
    def por_id(self, usuario_id: UUID, *, bloquear: bool = False) -> Usuario | None: ...
    def insertar(self, usuario: Usuario) -> bool: ...
    def rehashear(self, usuario: Usuario, hash_nuevo: str, ahora: datetime) -> None: ...
    def actualizar(self, usuario: Usuario) -> None: ...
    def listar(
        self,
        busqueda: str,
        rol: RolUsuario | None,
        activo: bool | None,
        pagina: int,
        tamano: int,
    ) -> Pagina[Usuario]: ...
    def conteos(self) -> list[tuple[str, bool, int]]: ...


class RepositorioSesion(Protocol):
    def revocar_usuario(
        self, usuario_id: UUID, ahora: datetime, motivo: str
    ) -> None: ...
    def insertar(self, sesion: Sesion) -> None: ...
    def por_id(self, sesion_id: UUID, *, bloquear: bool = False) -> Sesion | None: ...
    def por_refresh(self, hash_token: str) -> Sesion | None: ...
    def actualizar(self, sesion: Sesion) -> None: ...


class Transaccion(Protocol):
    usuarios: RepositorioUsuario
    sesiones: RepositorioSesion
    embarcaciones: RepositorioEmbarcacion
    auditoria: RepositorioAuditoria
    turnos: RepositorioTurnos
    especies: RepositorioEspecies
    lotes: RepositorioLotes
    pedidos: RepositorioPedidos
    pagos: RepositorioPagos
    logistica: RepositorioLogistica
    reportes: RepositorioReportes


class AbrirTransaccion(Protocol):
    def __call__(self) -> AbstractContextManager[Transaccion]: ...


class Contrasenas(Protocol):
    def generar_hash(self, contrasena: str) -> str: ...
    def verificar(self, contrasena: str, hash_guardado: str | None) -> bool: ...
    def necesita_rehash(self, hash_guardado: str) -> bool: ...


class Tokens(Protocol):
    def emitir_token(
        self, usuario: Usuario, sesion: Sesion, ahora: datetime
    ) -> str: ...
    def validar_token(self, token: str) -> tuple[UUID, UUID]: ...
