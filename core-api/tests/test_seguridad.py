from dataclasses import replace
from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from uuid import uuid4

from app.domain.entities.sesion import Sesion
from app.domain.entities.usuario import RolUsuario, Usuario
from app.infrastructure.security.gestores import GestorContrasenas, GestorJWT


def test_argon2id_y_rehash() -> None:
    gestor = GestorContrasenas(1, 8192, 1)
    contrasena = token_urlsafe(24)
    almacenada = gestor.generar_hash(contrasena)
    assert almacenada.startswith("$argon2id$")
    assert gestor.verificar(contrasena, almacenada)
    assert not gestor.verificar(contrasena, None)
    assert not gestor.verificar(contrasena, "hash inválido")
    assert not gestor.necesita_rehash(almacenada)
    assert GestorContrasenas(2, 8192, 1).necesita_rehash(almacenada)


def test_identidad_jwt_y_vigencia() -> None:
    ahora = datetime.now(UTC)
    rol = RolUsuario.PESCADOR
    usuario = Usuario(
        uuid4(),
        "Persona",
        "persona@example.org",
        "hash ficticio",
        rol,
        True,
        None,
        ahora,
        ahora,
    )
    sesion = Sesion(
        uuid4(), usuario.id, "hash ficticio", ahora, ahora + timedelta(minutes=1)
    )
    gestor = GestorJWT(token_urlsafe(32), "emisor", "audiencia", timedelta(minutes=15))
    assert usuario.tiene_rol(rol)
    assert gestor.validar_token(gestor.emitir_token(usuario, sesion, ahora)) == (
        usuario.id,
        sesion.id,
    )
    assert sesion.vigente(ahora)
    assert not sesion.vigente(sesion.fecha_expiracion)
    assert not replace(sesion, fecha_revocacion=ahora).vigente(ahora)
