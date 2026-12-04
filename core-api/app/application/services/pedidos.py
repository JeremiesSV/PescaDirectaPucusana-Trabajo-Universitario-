from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from app.application.services.auditoria import ServicioAuditoria
from app.application.services.desembarque import validar_especie_publicable
from app.application.services.gestion import actor_vigente
from app.application.services.logistica import ServicioRutas
from app.domain.entities.gestion import Pagina
from app.domain.entities.logistica import SeguimientoLogistico
from app.domain.entities.lotes import (
    Captura,
    EstadoLote,
    MovimientoInventario,
    TipoMovimiento,
)
from app.domain.entities.pedidos import (
    BorradorPedido,
    HistorialPedido,
    Pedido,
    ResumenPedido,
    VistaPedido,
)
from app.domain.entities.pedidos import EstadoPedido as E
from app.domain.entities.usuario import RolUsuario as Rol
from app.domain.entities.usuario import Usuario
from app.domain.errores import (
    EspecieNoPublicable,
    InventarioInvalido,
    PedidoInvalido,
    RecursoInexistente,
    SinPermiso,
    TransicionInvalida,
)
from app.domain.interfaces.auth import AbrirTransaccion, Transaccion
from app.domain.interfaces.pedidos import Instantanea
from app.domain.patterns.estado_pedido import ESTADOS_PEDIDO
from app.domain.patterns.estrategia_flete import ServicioFlete
from app.domain.patterns.pedido_builder import PedidoBuilder
from app.domain.structures.pila_borradores_pedido import PilaBorradoresPedido

LIMA = ZoneInfo("America/Lima")
ACCIONES = {
    E.PENDIENTE: Rol.RESTAURANTE,
    E.CANCELADO: Rol.RESTAURANTE,
    E.CONFIRMADO: Rol.PESCADOR,
    E.RECHAZADO: Rol.PESCADOR,
    E.EN_PREPARACION: Rol.PESCADOR,
    E.EN_TRANSITO: Rol.ADMINISTRADOR,
    E.ENTREGADO: Rol.ADMINISTRADOR,
}


class ServicioPedidos:
    def __init__(
        self,
        tx: AbrirTransaccion,
        flete: ServicioFlete,
        corte: dict[str, Decimal],
        empaque: dict[str, Decimal],
        hielo: Decimal | None,
    ) -> None:
        self.transaccion = tx
        self.flete = flete
        self.corte = corte
        self.empaque = empaque
        self.hielo = hielo

    @staticmethod
    def _visible(
        tx: Transaccion, id: UUID, actor: Usuario, bloquear: bool = False
    ) -> Pedido:
        pedido = tx.pedidos.obtener(id, bloquear=bloquear)
        if (
            pedido is None
            or (actor.rol == Rol.RESTAURANTE and pedido.comprador_id != actor.id)
            or (
                actor.rol == Rol.PESCADOR
                and (pedido.pescador_id != actor.id or pedido.estado == E.BORRADOR)
            )
        ):
            raise RecursoInexistente
        return pedido

    @staticmethod
    def _pila(tx: Transaccion, id: UUID) -> PilaBorradoresPedido[Instantanea]:
        pila: PilaBorradoresPedido[Instantanea] = PilaBorradoresPedido()
        for cambio in reversed(tx.pedidos.cambios(id)):
            pila.apilar(cambio)
        return pila

    def _builder(
        self, tx: Transaccion, borrador: BorradorPedido, *, validar: bool = False
    ) -> PedidoBuilder:
        builder = PedidoBuilder(self.corte, self.empaque, self.hielo)
        capturas = {}
        # Orden de bloqueo común para los lotes y sus inventarios.
        for id in sorted({d.lote_id for d in borrador.detalles}):
            captura = tx.lotes.obtener(id, None, bloquear=validar)
            if captura is None:
                raise RecursoInexistente
            capturas[id] = captura
        if validar:
            for especie in sorted({c.lote.especie_id for c in capturas.values()}):
                validar_especie_publicable(tx, especie, datetime.now(LIMA).date())
        for detalle in borrador.detalles:
            captura = capturas[detalle.lote_id]
            if validar and (
                captura.lote.estado != EstadoLote.PUBLICADO
                or detalle.cantidad_kg > captura.inventario.cantidad_disponible
            ):
                raise InventarioInvalido
            builder.agregar(captura, detalle)
        return builder

    def _cotizar(
        self, tx: Transaccion, builder: PedidoBuilder, zona: str
    ) -> ResumenPedido:
        ruta, zona_gestionada = ServicioRutas.para_zona(tx, zona)
        if zona_gestionada and ruta is None:
            return ResumenPedido(list(builder.detalles), None)
        return builder.construir(self.flete, zona, ruta.distancia_km if ruta else None)

    def seguimiento(self, actor: Usuario, id: UUID) -> SeguimientoLogistico:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, tuple(Rol))
            pedido = self._visible(tx, id, actual)
            despacho = tx.logistica.despacho(id)
            if despacho:
                return SeguimientoLogistico(despacho.ruta, despacho, pedido.costo_flete)
            _, borrador = self._pila(tx, id).consultar_cima()
            ruta, _ = ServicioRutas.para_zona(tx, borrador.zona)
            costo = self._vista(tx, pedido).resumen.costo_flete
            return SeguimientoLogistico(ruta, None, costo)

    def _vista(self, tx: Transaccion, pedido: Pedido) -> VistaPedido:
        pila = self._pila(tx, pedido.id)
        _, borrador = pila.consultar_cima()
        if pedido.estado == E.BORRADOR:
            try:
                resumen = self._cotizar(tx, self._builder(tx, borrador), borrador.zona)
            except PedidoInvalido:
                resumen = ResumenPedido([], None)
        else:
            resumen = ResumenPedido(tx.pedidos.detalles(pedido.id), pedido.costo_flete)
        return VistaPedido(
            pedido,
            borrador,
            resumen,
            tx.pedidos.historial(pedido.id),
            pedido.estado == E.BORRADOR and pila.longitud > 1,
        )

    def listar(
        self, actor: Usuario, estado: E | None, pagina: int, tamano: int
    ) -> Pagina[Pedido]:
        with self.transaccion() as tx:
            return tx.pedidos.listar(
                actor.id if actor.rol == Rol.RESTAURANTE else None,
                actor.id if actor.rol == Rol.PESCADOR else None,
                estado,
                pagina,
                tamano,
            )

    def consultar(self, actor: Usuario, id: UUID) -> VistaPedido:
        with self.transaccion() as tx:
            return self._vista(tx, self._visible(tx, id, actor, True))

    def crear(self, actor: Usuario, borrador: BorradorPedido) -> VistaPedido:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, (Rol.RESTAURANTE,))
            builder = self._builder(tx, borrador, validar=True)
            ahora = datetime.now(UTC)
            pedido = Pedido(
                uuid4(), actual.id, builder.pescador, None, E.BORRADOR, ahora, None
            )
            tx.pedidos.insertar(pedido)
            tx.pedidos.guardar_cambio(pedido.id, 0, borrador, ahora)
            return self._vista(tx, pedido)

    def editar(self, actor: Usuario, id: UUID, nuevo: BorradorPedido) -> VistaPedido:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, (Rol.RESTAURANTE,))
            pedido = self._visible(tx, id, actual, True)
            if pedido.estado != E.BORRADOR:
                raise TransicionInvalida
            orden, anterior = self._pila(tx, id).consultar_cima()
            if anterior != nuevo:
                builder = self._builder(tx, nuevo, validar=True)
                pedido = replace(pedido, pescador_id=builder.pescador)
                tx.pedidos.guardar(pedido)
                tx.pedidos.guardar_cambio(id, orden + 1, nuevo, datetime.now(UTC))
            return self._vista(tx, pedido)

    def deshacer(self, actor: Usuario, id: UUID) -> VistaPedido:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, (Rol.RESTAURANTE,))
            pedido = self._visible(tx, id, actual, True)
            if pedido.estado != E.BORRADOR:
                raise TransicionInvalida
            pila = self._pila(tx, id)
            if pila.longitud < 2:
                raise PedidoInvalido("No hay cambios para deshacer.")
            orden, _ = pila.desapilar()
            _, anterior = pila.consultar_cima()
            tx.pedidos.eliminar_cambio(id, orden)
            lote = (
                tx.lotes.obtener(anterior.detalles[0].lote_id, None)
                if anterior.detalles
                else None
            )
            pedido = replace(
                pedido, pescador_id=lote.lote.pescador_id if lote else None
            )
            tx.pedidos.guardar(pedido)
            return self._vista(tx, pedido)

    def eliminar(self, actor: Usuario, id: UUID) -> None:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, (Rol.RESTAURANTE,))
            pedido = self._visible(tx, id, actual, True)
            if pedido.estado != E.BORRADOR:
                raise TransicionInvalida
            tx.pedidos.eliminar_borrador(id)

    def cambiar_estado(
        self, actor: Usuario, id: UUID, destino: E, correlacion: UUID
    ) -> VistaPedido:
        rol = ACCIONES.get(destino)
        if rol is None or actor.rol != rol:
            raise SinPermiso
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, (rol,))
            pedido = self._visible(tx, id, actual, True)
            if pedido.estado == destino:
                return self._vista(tx, pedido)
            ESTADOS_PEDIDO[pedido.estado].avanzar(destino)
            ahora = datetime.now(UTC)
            if destino == E.PENDIENTE:
                _, borrador = self._pila(tx, id).consultar_cima()
                builder = self._builder(tx, borrador, validar=True)
                resumen = self._cotizar(tx, builder, borrador.zona)
                if (
                    not borrador.destino
                    or builder.pescador is None
                    or resumen.costo_flete is None
                ):
                    raise PedidoInvalido(
                        "Completa los productos y un destino con flete estimable antes de enviar."
                    )
                if resumen.costo_flete > Decimal("9999999999.99"):
                    raise PedidoInvalido("El flete excede el importe permitido.")
                nuevo_destino = tx.pedidos.destino(borrador.destino, borrador.zona)
                tx.pedidos.guardar_detalles(id, resumen.detalles)
                pedido = replace(
                    pedido,
                    pescador_id=builder.pescador,
                    destino_id=nuevo_destino,
                    costo_flete=resumen.costo_flete,
                )
            elif destino == E.CONFIRMADO:
                self._mover_existencias(tx, id, True, correlacion)
            elif destino == E.CANCELADO and pedido.estado in (
                E.CONFIRMADO,
                E.EN_PREPARACION,
            ):
                self._mover_existencias(tx, id, False, correlacion)
            elif destino == E.EN_TRANSITO:
                _, borrador = self._pila(tx, id).consultar_cima()
                ruta, _ = ServicioRutas.para_zona(tx, borrador.zona)
                if ruta is None:
                    raise PedidoInvalido(
                        "El destino no tiene una ruta disponible desde Pucusana."
                    )
                if ruta.distancia_km > Decimal("999999999.999"):
                    raise PedidoInvalido("La ruta excede la distancia soportada.")
                self._mover_existencias(tx, id, False, correlacion, despachar=True)
                tx.logistica.despachar(id, ruta, ahora)
            elif destino == E.ENTREGADO:
                if tx.logistica.despacho(id) is None:
                    raise TransicionInvalida
                tx.logistica.entregar(id, ahora)
            pedido = replace(pedido, estado=destino)
            tx.pedidos.guardar(pedido)
            tx.pedidos.guardar_historial(
                id, HistorialPedido(uuid4(), actual.id, destino, ahora)
            )
            ServicioAuditoria.registrar(
                tx.auditoria,
                actual.id,
                "PEDIDO_ESTADO_ACTUALIZADO",
                "PEDIDO",
                id,
                f"Pedido en estado {destino.value}.",
            )
            evento = uuid4()
            tx.lotes.registrar_evento(
                evento,
                {
                    "evento_id": str(evento),
                    "tipo": "pedido.estado_actualizado",
                    "version": 1,
                    "ocurrido_en": ahora.isoformat(),
                    "correlacion_id": str(correlacion),
                    "datos": {
                        "pedido_id": str(id),
                        "comprador_id": str(pedido.comprador_id),
                        "pescador_id": str(pedido.pescador_id),
                        "estado": destino.value,
                    },
                },
            )
            return self._vista(tx, pedido)

    @staticmethod
    def _mover_existencias(
        tx: Transaccion,
        pedido: UUID,
        comprometer: bool,
        correlacion: UUID,
        *,
        despachar: bool = False,
    ) -> None:
        detalles = sorted(
            tx.pedidos.detalles(pedido), key=lambda d: d.seleccion.lote_id
        )
        capturas: dict[UUID, Captura] = {}
        for detalle in detalles:
            id = detalle.seleccion.lote_id
            captura = tx.lotes.obtener(id, None, bloquear=True)
            if captura is None:
                raise RecursoInexistente
            capturas[id] = captura
        habilitadas = set()
        especies = (
            {c.lote.especie_id for c in capturas.values()} if not despachar else set()
        )
        for especie in sorted(especies):
            try:
                validar_especie_publicable(tx, especie, datetime.now(LIMA).date())
                habilitadas.add(especie)
            except EspecieNoPublicable:
                if comprometer:
                    raise
        for detalle in detalles:
            seleccion = detalle.seleccion
            captura = capturas[seleccion.lote_id]
            cantidad = seleccion.cantidad_kg
            inventario, lote = captura.inventario, captura.lote
            if comprometer and (
                lote.estado != EstadoLote.PUBLICADO
                or cantidad > inventario.cantidad_disponible
            ):
                raise InventarioInvalido
            comprometida = inventario.cantidad_comprometida + (
                cantidad if comprometer else -cantidad
            )
            if comprometida < 0:
                raise InventarioInvalido
            fisica = (
                inventario.cantidad_fisica - cantidad
                if despachar
                else inventario.cantidad_fisica
            )
            if fisica < comprometida:
                raise InventarioInvalido
            inventario = replace(
                inventario, cantidad_comprometida=comprometida, cantidad_fisica=fisica
            )
            if comprometer and inventario.cantidad_disponible == 0:
                lote.validar_transicion(EstadoLote.AGOTADO)
                lote = replace(lote, estado=EstadoLote.AGOTADO)
            if (
                not comprometer
                and lote.estado == EstadoLote.AGOTADO
                and lote.especie_id in habilitadas
            ):
                from app.application.services.lotes import ServicioLotes

                lote = ServicioLotes._transicion(
                    tx, lote, inventario, EstadoLote.PUBLICADO, correlacion
                )
            tx.lotes.guardar(lote, inventario)
            tipo = (
                TipoMovimiento.COMPROMISO
                if comprometer
                else TipoMovimiento.DESPACHO
                if despachar
                else TipoMovimiento.LIBERACION
            )
            tx.lotes.movimiento(
                MovimientoInventario(
                    uuid4(), inventario.id, tipo, cantidad, datetime.now(UTC), pedido
                )
            )
