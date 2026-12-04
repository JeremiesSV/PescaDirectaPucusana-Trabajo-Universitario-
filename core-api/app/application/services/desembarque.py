from dataclasses import replace
from datetime import UTC, date, datetime
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from app.application.services.auditoria import ServicioAuditoria
from app.application.services.gestion import actor_vigente
from app.domain.entities.desembarque import (
    Especie,
    RestriccionEspecie,
    TurnoDesembarque,
)
from app.domain.entities.gestion import Pagina
from app.domain.entities.usuario import RolUsuario, Usuario
from app.domain.errores import (
    EspecieNoPublicable,
    RecursoInexistente,
    TurnoFueraDeOrden,
)
from app.domain.interfaces.auth import AbrirTransaccion, Transaccion
from app.domain.patterns.estado_turno import ESTADOS, EstadoTurno
from app.domain.structures.cola_turnos import ColaTurnosFIFO

_LIMA = ZoneInfo("America/Lima")
_ADMIN = (RolUsuario.ADMINISTRADOR,)


def validar_especie_publicable(tx: Transaccion, especie_id: UUID, fecha: date) -> None:
    """Aplicar las reglas de especie dentro de la transacción que publique el lote."""
    especie = tx.especies.obtener(especie_id, bloquear=True)
    if especie is None:
        raise RecursoInexistente
    if not especie.activa or tx.especies.tiene_restriccion(especie_id, fecha):
        raise EspecieNoPublicable


class ServicioDesembarque:
    def __init__(self, transaccion: AbrirTransaccion) -> None:
        self.transaccion = transaccion

    def solicitar(self, actor: Usuario, embarcacion_id: UUID) -> TurnoDesembarque:
        with self.transaccion() as tx:
            pescador = actor_vigente(tx, actor, (RolUsuario.PESCADOR,))
            tx.turnos.bloquear_cola()
            barco = tx.embarcaciones.por_id(embarcacion_id, pescador.id, bloquear=True)
            if barco is None:
                raise RecursoInexistente
            turno = TurnoDesembarque(
                uuid4(),
                barco.id,
                barco.nombre,
                barco.matricula,
                tx.turnos.siguiente_orden(),
                EstadoTurno.EN_ESPERA,
                datetime.now(UTC),
            )
            tx.turnos.guardar(turno, True)
            ServicioAuditoria.registrar(
                tx.auditoria,
                pescador.id,
                "TURNO_SOLICITADO",
                "TURNO",
                turno.id,
                "Solicitud de turno de desembarque.",
            )
            resultado = tx.turnos.obtener(turno.id)
            assert resultado is not None
            return resultado

    def avanzar(
        self, actor: Usuario, id: UUID, destino: EstadoTurno
    ) -> TurnoDesembarque:
        with self.transaccion() as tx:
            administrador = actor_vigente(tx, actor, _ADMIN)
            tx.turnos.bloquear_cola()
            turno = tx.turnos.obtener(id)
            if turno is None:
                raise RecursoInexistente
            estado = ESTADOS[turno.estado].avanzar(destino)
            if turno.estado == EstadoTurno.EN_ESPERA:
                cola: ColaTurnosFIFO[UUID] = ColaTurnosFIFO()
                for pendiente in tx.turnos.pendientes():
                    cola.encolar(pendiente)
                if cola.esta_vacia() or cola.consultar_frente() != id:
                    raise TurnoFueraDeOrden
                cola.desencolar()
            ahora = datetime.now(UTC)
            nuevo = replace(
                turno,
                estado=estado,
                posicion=None,
                fecha_inicio=ahora
                if estado == EstadoTurno.DESEMBARCANDO
                else turno.fecha_inicio,
                fecha_fin=ahora
                if estado == EstadoTurno.DESEMBARQUE_FINALIZADO
                else turno.fecha_fin,
            )
            tx.turnos.guardar(nuevo, False)
            ServicioAuditoria.registrar(
                tx.auditoria,
                administrador.id,
                "TURNO_AVANZADO",
                "TURNO",
                id,
                f"{turno.estado.value} → {estado.value}.",
            )
            return nuevo

    def listar(
        self, actor: Usuario, vista: str, pagina: int, tamano: int
    ) -> Pagina[TurnoDesembarque]:
        with self.transaccion() as tx:
            propietario = actor.id if actor.rol == RolUsuario.PESCADOR else None
            return tx.turnos.listar(propietario, vista, pagina, tamano)


class ServicioEspecies:
    def __init__(self, transaccion: AbrirTransaccion) -> None:
        self.transaccion = transaccion

    def listar(
        self, busqueda: str, activa: bool | None, pagina: int, tamano: int
    ) -> Pagina[Especie]:
        with self.transaccion() as tx:
            return tx.especies.listar(busqueda, activa, pagina, tamano)

    def guardar(
        self,
        actor: Usuario,
        nombre: str,
        categoria: str,
        activa: bool,
        id: UUID | None = None,
    ) -> Especie:
        with self.transaccion() as tx:
            administrador = actor_vigente(tx, actor, _ADMIN)
            anterior = tx.especies.obtener(id, bloquear=True) if id else None
            if id and anterior is None:
                raise RecursoInexistente
            especie = Especie(id or uuid4(), nombre, categoria, activa)
            if anterior != especie:
                tx.especies.guardar(especie, id is None)
                accion = "ESPECIE_REGISTRADA" if id is None else "ESPECIE_ACTUALIZADA"
                descripcion = "Especie activa." if activa else "Especie inactiva."
                ServicioAuditoria.registrar(
                    tx.auditoria,
                    administrador.id,
                    accion,
                    "ESPECIE",
                    especie.id,
                    descripcion,
                )
            return especie

    def listar_restricciones(
        self, id: UUID, vigente: bool | None, pagina: int, tamano: int
    ) -> Pagina[RestriccionEspecie]:
        with self.transaccion() as tx:
            if tx.especies.obtener(id) is None:
                raise RecursoInexistente
            return tx.especies.listar_restricciones(
                id, datetime.now(_LIMA).date(), vigente, pagina, tamano
            )

    def guardar_restriccion(
        self,
        actor: Usuario,
        especie: UUID,
        inicio: date,
        fin: date,
        motivo: str,
        id: UUID | None = None,
    ) -> RestriccionEspecie:
        with self.transaccion() as tx:
            administrador = actor_vigente(tx, actor, _ADMIN)
            if tx.especies.obtener(especie, bloquear=True) is None:
                raise RecursoInexistente
            hoy = datetime.now(_LIMA).date()
            anterior = tx.especies.restriccion(id, especie, hoy) if id else None
            if id and anterior is None:
                raise RecursoInexistente
            restriccion = RestriccionEspecie(
                id or uuid4(), especie, inicio, fin, motivo, inicio <= hoy <= fin
            )
            if anterior != restriccion:
                tx.especies.guardar_restriccion(restriccion, id is None)
                accion = (
                    "RESTRICCION_REGISTRADA"
                    if id is None
                    else "RESTRICCION_ACTUALIZADA"
                )
                ServicioAuditoria.registrar(
                    tx.auditoria,
                    administrador.id,
                    accion,
                    "RESTRICCION",
                    restriccion.id,
                    "Cambio de restricción operativa por especie.",
                )
            return restriccion
