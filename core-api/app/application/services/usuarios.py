from datetime import UTC, datetime
from uuid import uuid4

from app.domain.entities.usuario import RolUsuario, Usuario
from app.domain.errores import ClaveInvalida, CorreoDuplicado, SinPermiso
from app.domain.interfaces.auth import AbrirTransaccion, Contrasenas


def validar_clave(contrasena: str, rol: RolUsuario) -> None:
    minimo = 12 if rol == RolUsuario.ADMINISTRADOR else 10
    if (
        not minimo <= len(contrasena) <= 128
        or not any(c.isalpha() for c in contrasena)
        or not any(c.isdigit() for c in contrasena)
    ):
        raise ClaveInvalida


class ServicioUsuarios:
    def __init__(self, transaccion: AbrirTransaccion, contrasenas: Contrasenas) -> None:
        self.transaccion = transaccion
        self.contrasenas = contrasenas

    def registrar(
        self,
        nombre: str,
        correo: str,
        contrasena: str,
        rol: RolUsuario,
        telefono: str | None,
    ) -> Usuario:
        if rol not in (RolUsuario.PESCADOR, RolUsuario.RESTAURANTE):
            raise SinPermiso
        usuario = self._crear(nombre, correo, contrasena, rol, telefono)
        with self.transaccion() as tx:
            if not tx.usuarios.insertar(usuario):
                raise CorreoDuplicado
        return usuario

    def crear_admin(self, nombre: str, correo: str, contrasena: str) -> bool:
        with self.transaccion() as tx:
            if tx.usuarios.por_correo(correo.lower()) is not None:
                return False
            usuario = self._crear(
                nombre, correo, contrasena, RolUsuario.ADMINISTRADOR, None
            )
            return tx.usuarios.insertar(usuario)

    def correo_registrado(self, correo: str) -> bool:
        with self.transaccion() as tx:
            return tx.usuarios.por_correo(correo.lower()) is not None

    def resumen(self) -> dict[str, int | dict[RolUsuario, int]]:
        por_rol = dict.fromkeys(RolUsuario, 0)
        activos = inactivos = 0
        with self.transaccion() as tx:
            for rol, activo, cantidad in tx.usuarios.conteos():
                por_rol[RolUsuario(rol)] += cantidad
                if activo:
                    activos += cantidad
                else:
                    inactivos += cantidad
        return {
            "total": activos + inactivos,
            "activos": activos,
            "inactivos": inactivos,
            "por_rol": por_rol,
        }

    def _crear(
        self,
        nombre: str,
        correo: str,
        contrasena: str,
        rol: RolUsuario,
        telefono: str | None,
    ) -> Usuario:
        validar_clave(contrasena, rol)
        ahora = datetime.now(UTC)
        return Usuario(
            uuid4(),
            nombre,
            correo.lower(),
            self.contrasenas.generar_hash(contrasena),
            rol,
            True,
            telefono,
            ahora,
            ahora,
        )
