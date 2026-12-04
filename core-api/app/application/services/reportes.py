from uuid import UUID

from app.application.services.gestion import actor_vigente
from app.domain.entities.usuario import RolUsuario as Rol
from app.domain.entities.usuario import Usuario
from app.domain.errores import PedidoInvalido, SinPermiso
from app.domain.interfaces.auth import AbrirTransaccion
from app.domain.interfaces.reportes import FiltrosReporte, Reporte, Seccion

_LOTES = frozenset({"REGISTRADO", "PUBLICADO", "AGOTADO", "RETIRADO"})
_PEDIDOS = frozenset(
    {
        "PENDIENTE",
        "CONFIRMADO",
        "EN_PREPARACION",
        "EN_TRANSITO",
        "ENTREGADO",
        "RECHAZADO",
        "CANCELADO",
    }
)


class ServicioReportes:
    def __init__(self, transaccion: AbrirTransaccion) -> None:
        self.transaccion = transaccion

    def consultar(
        self, actor: Usuario, seccion: Seccion, filtros: FiltrosReporte
    ) -> Reporte:
        if filtros.desde and filtros.hasta and filtros.desde >= filtros.hasta:
            raise PedidoInvalido("El inicio del periodo debe preceder a su fin.")
        estados = _LOTES if seccion in ("capturas", "inventario") else _PEDIDOS
        if filtros.estado and filtros.estado not in estados:
            raise PedidoInvalido("El estado elegido no corresponde al reporte.")
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, tuple(Rol))
            if actual.rol == Rol.RESTAURANTE and seccion in ("capturas", "inventario"):
                raise SinPermiso
            return tx.reportes.consultar(actual, seccion, filtros)

    def traza_lote(
        self, actor: Usuario, id: UUID, pedido: UUID | None
    ) -> dict[str, object]:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, tuple(Rol))
            return tx.reportes.traza_lote(actual, id, pedido)

    def traza_pedido(self, actor: Usuario, id: UUID) -> dict[str, object]:
        with self.transaccion() as tx:
            actual = actor_vigente(tx, actor, tuple(Rol))
            retorno = tx.reportes.traza_pedido(actual, id)
            retorno["despacho"] = tx.logistica.despacho(id)
            return retorno
