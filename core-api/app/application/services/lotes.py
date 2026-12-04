from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from app.application.services.auditoria import ServicioAuditoria
from app.application.services.desembarque import validar_especie_publicable
from app.application.services.gestion import actor_vigente
from app.domain.entities.desembarque import Especie
from app.domain.entities.gestion import Pagina
from app.domain.entities.lotes import (
    Captura,
    EstadoLote,
    Inventario,
    LotePesca,
    MovimientoInventario,
    OfertaCatalogo,
    TipoMovimiento,
)
from app.domain.entities.usuario import RolUsuario, Usuario
from app.domain.errores import (
    DesembarqueIncompleto,
    InventarioInvalido,
    RecursoInexistente,
    TransicionInvalida,
)
from app.domain.interfaces.auth import AbrirTransaccion, Transaccion
from app.domain.patterns.estado_turno import EstadoTurno
from app.domain.patterns.lote_pesca_factory import CreadorLotePesca
from app.domain.structures.indice_catalogo_avl import IndiceCatalogoAVL

_LIMA = ZoneInfo("America/Lima")
_PESCADOR = (RolUsuario.PESCADOR,)
_MAXIMO_STOCK = Decimal("999999999.999")


class ServicioLotes:
    def __init__(
        self, transaccion: AbrirTransaccion, fabrica: CreadorLotePesca
    ) -> None:
        self.transaccion = transaccion
        self.fabrica = fabrica

    def registrar(
        self,
        actor: Usuario,
        desembarque: UUID,
        especie: UUID,
        peso: Decimal,
        precio: Decimal,
    ) -> Captura:
        with self.transaccion() as tx:
            pescador = actor_vigente(tx, actor, _PESCADOR)
            turno = tx.turnos.obtener(desembarque)
            if (
                turno is None
                or tx.embarcaciones.por_id(turno.embarcacion_id, pescador.id) is None
            ):
                raise RecursoInexistente
            if turno.estado not in (
                EstadoTurno.DESEMBARQUE_FINALIZADO,
                EstadoTurno.DESPACHADA,
            ):
                raise DesembarqueIncompleto
            validar_especie_publicable(tx, especie, datetime.now(_LIMA).date())
            lote, inventario = self.fabrica.registrar(
                desembarque, especie, pescador.id, peso, precio
            )
            tx.lotes.insertar(lote, inventario)
            self._movimiento(tx, inventario, TipoMovimiento.INGRESO, peso)
            self._auditar(
                tx,
                pescador.id,
                lote.id,
                "LOTE_REGISTRADO",
                "Registro de captura e ingreso inicial.",
            )
            return self._captura(tx, lote.id, pescador.id)

    def cambiar_estado(
        self, actor: Usuario, id: UUID, destino: EstadoLote, correlacion: UUID
    ) -> Captura:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, _PESCADOR)
            captura = self._captura(tx, id, actual.id, bloquear=True)
            if destino not in (EstadoLote.PUBLICADO, EstadoLote.RETIRADO):
                raise TransicionInvalida
            if captura.lote.estado == destino:
                return captura
            nuevo = self._transicion(
                tx, captura.lote, captura.inventario, destino, correlacion
            )
            tx.lotes.guardar(nuevo, captura.inventario)
            self._auditar(
                tx,
                actual.id,
                id,
                "LOTE_PUBLICADO"
                if destino == EstadoLote.PUBLICADO
                else "LOTE_RETIRADO",
                "Cambio del estado comercial del lote.",
            )
            return replace(captura, lote=nuevo)

    def ajustar(
        self,
        actor: Usuario,
        id: UUID,
        tipo: TipoMovimiento,
        cantidad: Decimal,
        correlacion: UUID,
    ) -> Captura:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, _PESCADOR)
            captura = self._captura(tx, id, actual.id, bloquear=True)
            if captura.lote.estado == EstadoLote.RETIRADO or tipo not in (
                TipoMovimiento.AJUSTE_ENTRADA,
                TipoMovimiento.AJUSTE_SALIDA,
            ):
                raise TransicionInvalida
            if not cantidad.is_finite() or cantidad <= 0:
                raise InventarioInvalido
            inventario = captura.inventario
            delta = cantidad if tipo == TipoMovimiento.AJUSTE_ENTRADA else -cantidad
            fisica = inventario.cantidad_fisica + delta
            if fisica < inventario.cantidad_comprometida or fisica > _MAXIMO_STOCK:
                raise InventarioInvalido
            inventario = replace(inventario, cantidad_fisica=fisica)
            lote = captura.lote
            if (
                lote.estado == EstadoLote.PUBLICADO
                and inventario.cantidad_disponible == 0
            ):
                lote = self._transicion(
                    tx, lote, inventario, EstadoLote.AGOTADO, correlacion
                )
            tx.lotes.guardar(lote, inventario)
            self._movimiento(tx, inventario, tipo, cantidad)
            self._auditar(tx, actual.id, id, "INVENTARIO_AJUSTADO", tipo.value)
            if lote.estado != captura.lote.estado:
                self._auditar(
                    tx,
                    actual.id,
                    id,
                    "LOTE_AGOTADO",
                    "Disponibilidad comercial agotada.",
                )
            return replace(captura, lote=lote, inventario=inventario)

    def listar(
        self, actor: Usuario, embarcacion: UUID | None, pagina: int, tamano: int
    ) -> Pagina[Captura]:
        with self.transaccion() as tx:
            propietario = actor.id if actor.rol == RolUsuario.PESCADOR else None
            return tx.lotes.listar(propietario, embarcacion, pagina, tamano)

    def movimientos(
        self, actor: Usuario, id: UUID, pagina: int, tamano: int
    ) -> Pagina[MovimientoInventario]:
        with self.transaccion() as tx:
            propietario = actor.id if actor.rol == RolUsuario.PESCADOR else None
            captura = self._captura(tx, id, propietario)
            return tx.lotes.movimientos(captura.inventario.id, pagina, tamano)

    def especies(self, pagina: int, tamano: int) -> Pagina[Especie]:
        with self.transaccion() as tx:
            return tx.lotes.especies_publicables(
                datetime.now(_LIMA).date(), pagina, tamano
            )

    def catalogo(
        self,
        busqueda: str,
        especie: str,
        minimo: Decimal | None,
        maximo: Decimal | None,
        disponible: Decimal | None,
        pagina: int,
        tamano: int,
    ) -> Pagina[OfertaCatalogo]:
        with self.transaccion() as tx:
            ofertas = tx.lotes.ofertas(datetime.now(_LIMA).date())
        indice = IndiceCatalogoAVL()
        for oferta in ofertas:
            indice.insertar(oferta)
        resultados = [
            oferta
            for oferta in indice.buscar(minimo, maximo)
            if (not especie or especie.casefold() in oferta.especie.casefold())
            and (
                not busqueda
                or busqueda.casefold()
                in f"{oferta.especie} {oferta.embarcacion} {oferta.id}".casefold()
            )
            and (disponible is None or oferta.cantidad_disponible >= disponible)
        ]
        desde = (pagina - 1) * tamano
        return Pagina(
            resultados[desde : desde + tamano], len(resultados), pagina, tamano
        )

    @staticmethod
    def _captura(
        tx: Transaccion, id: UUID, propietario: UUID | None, *, bloquear: bool = False
    ) -> Captura:
        captura = tx.lotes.obtener(id, propietario, bloquear=bloquear)
        if captura is None:
            raise RecursoInexistente
        return captura

    @staticmethod
    def _transicion(
        tx: Transaccion,
        lote: LotePesca,
        inventario: Inventario,
        destino: EstadoLote,
        correlacion: UUID,
    ) -> LotePesca:
        lote.validar_transicion(destino)
        if destino == EstadoLote.RETIRADO and inventario.cantidad_comprometida > 0:
            raise InventarioInvalido
        if destino == EstadoLote.PUBLICADO:
            if inventario.cantidad_disponible <= 0:
                raise InventarioInvalido
            validar_especie_publicable(tx, lote.especie_id, datetime.now(_LIMA).date())
            evento = uuid4()
            tx.lotes.registrar_evento(
                evento,
                {
                    "evento_id": str(evento),
                    "tipo": "lote.publicado",
                    "version": 1,
                    "ocurrido_en": datetime.now(UTC).isoformat(),
                    "correlacion_id": str(correlacion),
                    "datos": {
                        "lote_id": str(lote.id),
                        "especie_id": str(lote.especie_id),
                        "pescador_id": str(lote.pescador_id),
                        "desembarque_id": str(lote.desembarque_id),
                    },
                },
            )
        return replace(lote, estado=destino)

    @staticmethod
    def _movimiento(
        tx: Transaccion, inventario: Inventario, tipo: TipoMovimiento, cantidad: Decimal
    ) -> None:
        tx.lotes.movimiento(
            MovimientoInventario(
                uuid4(), inventario.id, tipo, cantidad, datetime.now(UTC)
            )
        )

    @staticmethod
    def _auditar(
        tx: Transaccion, actor: UUID, lote: UUID, accion: str, descripcion: str
    ) -> None:
        ServicioAuditoria.registrar(
            tx.auditoria, actor, accion, "LOTE", lote, descripcion
        )
