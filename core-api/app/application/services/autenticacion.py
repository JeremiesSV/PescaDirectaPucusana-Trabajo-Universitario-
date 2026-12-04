from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from uuid import uuid4

from app.domain.entities.sesion import Sesion
from app.domain.entities.usuario import Usuario
from app.domain.errores import CredencialesInvalidas, CuentaDeshabilitada
from app.domain.interfaces.auth import AbrirTransaccion, Contrasenas, Tokens


@dataclass(frozen=True)
class ResultadoAutenticacion:
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    vencimiento: datetime


def hash_refresh(token: str) -> str:
    return sha256(token.encode()).hexdigest()


class ServicioAutenticacion:
    def __init__(
        self,
        transaccion: AbrirTransaccion,
        contrasenas: Contrasenas,
        tokens: Tokens,
        vigencia: timedelta,
    ) -> None:
        self.transaccion = transaccion
        self.contrasenas = contrasenas
        self.tokens = tokens
        self.vigencia = vigencia

    def iniciar_sesion(
        self, correo: str, contrasena: str, agente: str | None
    ) -> ResultadoAutenticacion:
        with self.transaccion() as tx:
            usuario = tx.usuarios.por_correo(correo.lower(), bloquear=True)
            hash_guardado = usuario.password_hash if usuario else None
            if (
                not self.contrasenas.verificar(contrasena, hash_guardado)
                or usuario is None
            ):
                raise CredencialesInvalidas
            if not usuario.activo:
                raise CuentaDeshabilitada
            ahora = datetime.now(UTC)
            if self.contrasenas.necesita_rehash(usuario.password_hash):
                tx.usuarios.rehashear(
                    usuario, self.contrasenas.generar_hash(contrasena), ahora
                )
            token = token_urlsafe(32)
            sesion = Sesion(
                uuid4(),
                usuario.id,
                hash_refresh(token),
                ahora,
                ahora + self.vigencia,
                agente_usuario=agente[:255] if agente else None,
            )
            tx.sesiones.insertar(sesion)
            return self._resultado(usuario, sesion, token, ahora)

    def renovar(self, token: str) -> ResultadoAutenticacion:
        hash_token = hash_refresh(token)
        with self.transaccion() as tx:
            sesion = tx.sesiones.por_refresh(hash_token)
            ahora = datetime.now(UTC)
            if sesion is None or not sesion.vigente(ahora):
                raise CredencialesInvalidas
            if hash_token in sesion.refresh_hashes_usados:
                tx.sesiones.actualizar(
                    replace(
                        sesion,
                        fecha_revocacion=ahora,
                        motivo_revocacion="ROTACION_REUTILIZADA",
                    )
                )
            else:
                usuario = tx.usuarios.por_id(sesion.usuario_id)
                if usuario is None:
                    raise CredencialesInvalidas
                if not usuario.activo:
                    raise CuentaDeshabilitada
                nuevo = token_urlsafe(32)
                tx.sesiones.actualizar(
                    replace(
                        sesion,
                        refresh_token_hash=hash_refresh(nuevo),
                        refresh_hashes_usados=(
                            *sesion.refresh_hashes_usados,
                            hash_token,
                        ),
                    )
                )
                return self._resultado(usuario, sesion, nuevo, ahora)
        # Confirmar la revocación antes de traducir la reutilización a HTTP 401.
        raise CredencialesInvalidas

    def cerrar_sesion(self, acceso: str | None, refresh: str | None) -> None:
        identidad = None
        if acceso:
            try:
                identidad = self.tokens.validar_token(acceso)
            except CredencialesInvalidas:
                pass
        with self.transaccion() as tx:
            sesion = None
            if identidad:
                usuario_id, sesion_id = identidad
                candidata = tx.sesiones.por_id(sesion_id, bloquear=True)
                if candidata is not None and candidata.usuario_id == usuario_id:
                    sesion = candidata
            if sesion is None and refresh:
                sesion = tx.sesiones.por_refresh(hash_refresh(refresh))
            if sesion is not None and sesion.fecha_revocacion is None:
                tx.sesiones.actualizar(
                    replace(
                        sesion,
                        fecha_revocacion=datetime.now(UTC),
                        motivo_revocacion="CIERRE_SESION",
                    )
                )

    def autenticar(self, token: str) -> Usuario:
        usuario_id, sesion_id = self.tokens.validar_token(token)
        with self.transaccion() as tx:
            sesion = tx.sesiones.por_id(sesion_id)
            if (
                sesion is None
                or sesion.usuario_id != usuario_id
                or not sesion.vigente(datetime.now(UTC))
            ):
                raise CredencialesInvalidas
            usuario = tx.usuarios.por_id(usuario_id)
            if usuario is None:
                raise CredencialesInvalidas
            if not usuario.activo:
                raise CuentaDeshabilitada
            return usuario

    def _resultado(
        self, usuario: Usuario, sesion: Sesion, token: str, ahora: datetime
    ) -> ResultadoAutenticacion:
        return ResultadoAutenticacion(
            self.tokens.emitir_token(usuario, sesion, ahora),
            token,
            sesion.fecha_expiracion,
        )
