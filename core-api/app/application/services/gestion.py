from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.application.services.auditoria import ServicioAuditoria
from app.application.services.usuarios import validar_clave
from app.domain.entities.gestion import Embarcacion, Pagina, RegistroAuditoria
from app.domain.entities.usuario import RolUsuario, Usuario
from app.domain.errores import (
    ClaveActualInvalida,
    CredencialesInvalidas,
    CuentaDeshabilitada,
    RecursoInexistente,
    SinPermiso,
)
from app.domain.interfaces.auth import AbrirTransaccion, Contrasenas, Transaccion


def actor_vigente(
    tx: Transaccion, actor: Usuario, roles: tuple[RolUsuario, ...] = ()
) -> Usuario:
    actual = tx.usuarios.por_id(actor.id, bloquear=True)
    if actual is None or actual.rol != actor.rol:
        raise CredencialesInvalidas
    if not actual.activo:
        raise CuentaDeshabilitada
    if roles and actual.rol not in roles:
        raise SinPermiso
    return actual


class ServicioPerfiles:
    def __init__(self, transaccion: AbrirTransaccion, contrasenas: Contrasenas) -> None:
        self.transaccion = transaccion
        self.contrasenas = contrasenas

    def actualizar(
        self, actor: Usuario, nombre: str, correo: str, telefono: str | None
    ) -> Usuario:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor)
            correo = correo.lower()
            if (actual.nombre, actual.correo, actual.telefono) == (
                nombre,
                correo,
                telefono,
            ):
                return actual
            nuevo = replace(
                actual,
                nombre=nombre,
                correo=correo,
                telefono=telefono,
                fecha_actualizacion=datetime.now(UTC),
            )
            tx.usuarios.actualizar(nuevo)
            ServicioAuditoria.registrar(
                tx.auditoria,
                actual.id,
                "PERFIL_ACTUALIZADO",
                "USUARIO",
                actual.id,
                "Actualización de datos del perfil.",
            )
            return nuevo

    def cambiar_contrasena(self, actor: Usuario, anterior: str, nueva: str) -> None:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor)
            if not self.contrasenas.verificar(anterior, actual.password_hash):
                raise ClaveActualInvalida
            validar_clave(nueva, actual.rol)
            ahora = datetime.now(UTC)
            tx.usuarios.rehashear(actual, self.contrasenas.generar_hash(nueva), ahora)
            tx.sesiones.revocar_usuario(actual.id, ahora, "ADMIN")
            ServicioAuditoria.registrar(
                tx.auditoria,
                actual.id,
                "CONTRASENA_CAMBIADA",
                "USUARIO",
                actual.id,
                "Cambio de contraseña por el titular.",
            )


class ServicioAdministracion:
    def __init__(self, transaccion: AbrirTransaccion) -> None:
        self.transaccion = transaccion

    def listar(
        self,
        busqueda: str,
        rol: RolUsuario | None,
        activo: bool | None,
        pagina: int,
        tamano: int,
    ) -> Pagina[Usuario]:
        with self.transaccion() as tx:
            return tx.usuarios.listar(busqueda, rol, activo, pagina, tamano)

    def actualizar(
        self, actor: Usuario, usuario_id: UUID, rol: RolUsuario, activo: bool
    ) -> Usuario:
        with self.transaccion() as tx:
            admin = actor_vigente(tx, actor, (RolUsuario.ADMINISTRADOR,))
            destino = tx.usuarios.por_id(usuario_id)
            if destino is None:
                raise RecursoInexistente
            if (
                destino.rol == RolUsuario.ADMINISTRADOR
                or rol == RolUsuario.ADMINISTRADOR
            ):
                raise SinPermiso
            actual = tx.usuarios.por_id(usuario_id, bloquear=True)
            if actual is None:
                raise RecursoInexistente
            if actual.rol == RolUsuario.ADMINISTRADOR:
                raise SinPermiso
            cambio_rol = rol != actual.rol
            cambio_activo = activo != actual.activo
            if not cambio_rol and not cambio_activo:
                return actual
            ahora = datetime.now(UTC)
            nuevo = replace(actual, rol=rol, activo=activo, fecha_actualizacion=ahora)
            tx.usuarios.actualizar(nuevo)
            if cambio_rol or not activo:
                motivo = (
                    "CUENTA_DESACTIVADA"
                    if cambio_activo and not activo
                    else "CAMBIO_ROL"
                )
                tx.sesiones.revocar_usuario(usuario_id, ahora, motivo)
            if cambio_rol:
                ServicioAuditoria.registrar(
                    tx.auditoria,
                    admin.id,
                    "ROL_CAMBIADO",
                    "USUARIO",
                    usuario_id,
                    f"Rol: {actual.rol.value} → {rol.value}.",
                )
            if cambio_activo:
                accion = "CUENTA_ACTIVADA" if activo else "CUENTA_DESACTIVADA"
                descripcion = (
                    "Activación de cuenta." if activo else "Desactivación de cuenta."
                )
                ServicioAuditoria.registrar(
                    tx.auditoria, admin.id, accion, "USUARIO", usuario_id, descripcion
                )
            return nuevo

    def auditoria(self, pagina: int, tamano: int) -> Pagina[RegistroAuditoria]:
        with self.transaccion() as tx:
            return tx.auditoria.listar(pagina, tamano)


class ServicioEmbarcaciones:
    def __init__(self, transaccion: AbrirTransaccion) -> None:
        self.transaccion = transaccion

    def listar(
        self, actor: Usuario, busqueda: str, pagina: int, tamano: int
    ) -> Pagina[Embarcacion]:
        with self.transaccion() as tx:
            propietario = actor.id if actor.rol == RolUsuario.PESCADOR else None
            return tx.embarcaciones.listar(propietario, busqueda, pagina, tamano)

    def guardar(
        self, actor: Usuario, nombre: str, matricula: str, id: UUID | None = None
    ) -> Embarcacion:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, (RolUsuario.PESCADOR,))
            anterior = (
                tx.embarcaciones.por_id(id, actual.id, bloquear=True) if id else None
            )
            if anterior is None and id is not None:
                raise RecursoInexistente
            if anterior is not None and (anterior.nombre, anterior.matricula) == (
                nombre,
                matricula,
            ):
                return anterior
            barco = Embarcacion(id or uuid4(), actual.id, nombre, matricula)
            tx.embarcaciones.guardar(barco, nueva=id is None)
            accion = (
                "EMBARCACION_REGISTRADA" if id is None else "EMBARCACION_ACTUALIZADA"
            )
            descripcion = (
                "Registro de embarcación propia."
                if id is None
                else "Actualización de embarcación propia."
            )
            ServicioAuditoria.registrar(
                tx.auditoria, actual.id, accion, "EMBARCACION", barco.id, descripcion
            )
            resultado = tx.embarcaciones.por_id(barco.id, actual.id)
            if resultado is None:
                raise RecursoInexistente
            return resultado
