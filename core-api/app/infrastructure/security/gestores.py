from datetime import datetime, timedelta
from secrets import token_urlsafe
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError

from app.domain.entities.sesion import Sesion
from app.domain.entities.usuario import Usuario
from app.domain.errores import CredencialesInvalidas


class GestorContrasenas:
    def __init__(self, tiempo: int, memoria: int, paralelismo: int) -> None:
        self._argon = PasswordHasher(
            time_cost=tiempo, memory_cost=memoria, parallelism=paralelismo, type=Type.ID
        )
        self._ficticio = self.generar_hash(token_urlsafe(32))

    def generar_hash(self, contrasena: str) -> str:
        return self._argon.hash(contrasena)

    def verificar(self, contrasena: str, hash_guardado: str | None) -> bool:
        try:
            verificado = self._argon.verify(hash_guardado or self._ficticio, contrasena)
        except (VerificationError, InvalidHashError, UnicodeError):
            return False
        return bool(verificado and hash_guardado)

    def necesita_rehash(self, hash_guardado: str) -> bool:
        return self._argon.check_needs_rehash(hash_guardado)


class GestorJWT:
    def __init__(
        self, secreto: str, emisor: str, audiencia: str, duracion: timedelta
    ) -> None:
        self._secreto = secreto
        self._emisor = emisor
        self._audiencia = audiencia
        self._duracion = duracion

    def emitir_token(self, usuario: Usuario, sesion: Sesion, ahora: datetime) -> str:
        return jwt.encode(
            {
                "iss": self._emisor,
                "aud": self._audiencia,
                "sub": str(usuario.id),
                "sid": str(sesion.id),
                "rol": usuario.rol.value,
                "jti": str(uuid4()),
                "iat": ahora,
                "exp": min(ahora + self._duracion, sesion.fecha_expiracion),
                "typ": "acceso",
            },
            self._secreto,
            algorithm="HS256",
        )

    def validar_token(self, token: str) -> tuple[UUID, UUID]:
        try:
            claims = jwt.decode(
                token,
                self._secreto,
                algorithms=["HS256"],
                issuer=self._emisor,
                audience=self._audiencia,
                options={
                    "require": [
                        "iss",
                        "aud",
                        "exp",
                        "iat",
                        "sub",
                        "sid",
                        "rol",
                        "jti",
                        "typ",
                    ]
                },
            )
            if claims["typ"] != "acceso":
                raise CredencialesInvalidas
            return UUID(claims["sub"]), UUID(claims["sid"])
        except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError) as error:
            raise CredencialesInvalidas from error
