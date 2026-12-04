from decimal import Decimal
from uuid import UUID, uuid4

from app.application.services.auditoria import ServicioAuditoria
from app.application.services.gestion import actor_vigente
from app.domain.entities.logistica import (
    AristaLogistica,
    NodoLogistico,
    RutaDistribucion,
)
from app.domain.entities.usuario import RolUsuario, Usuario
from app.domain.errores import PedidoInvalido, RecursoInexistente
from app.domain.interfaces.auth import AbrirTransaccion, Transaccion
from app.domain.structures.grafo_logistico import GrafoLogistico

ORIGEN_DPA = UUID("79000000-0000-4000-8000-000000000001")


class ServicioRutas:
    def __init__(self, tx: AbrirTransaccion) -> None:
        self.transaccion = tx

    @staticmethod
    def _grafo(
        nodos: list[NodoLogistico], aristas: list[AristaLogistica]
    ) -> GrafoLogistico:
        grafo = GrafoLogistico()
        for nodo in nodos:
            grafo.agregar_nodo(nodo.id)
        for arista in aristas:
            grafo.conectar(arista.origen_id, arista.destino_id, arista.distancia_km)
        return grafo

    @classmethod
    def para_zona(
        cls, tx: Transaccion, zona: str
    ) -> tuple[RutaDistribucion | None, bool]:
        nodos, aristas = tx.logistica.red()
        destinos = [n.id for n in nodos if n.zona == zona and n.id != ORIGEN_DPA]
        grafo = cls._grafo(nodos, aristas)
        caminos = [
            ruta
            for destino in destinos
            if (ruta := grafo.dijkstra(ORIGEN_DPA, destino)) is not None
        ]
        if not caminos:
            return None, bool(destinos)
        ids, distancia = min(caminos, key=lambda camino: (camino[1], camino[0]))
        por_id = {n.id: n for n in nodos}
        return RutaDistribucion([por_id[id] for id in ids], distancia), True

    def red(self, actor: Usuario) -> tuple[list[NodoLogistico], list[AristaLogistica]]:
        with self.transaccion() as tx:
            actor_vigente(tx, actor, (RolUsuario.ADMINISTRADOR,))
            return tx.logistica.red()

    def guardar_nodo(self, actor: Usuario, nodo: NodoLogistico, *, crear: bool) -> None:
        with self.transaccion() as tx:
            actor_vigente(tx, actor, (RolUsuario.ADMINISTRADOR,))
            if not tx.logistica.guardar_nodo(nodo, crear=crear):
                raise RecursoInexistente
            ServicioAuditoria.registrar(
                tx.auditoria,
                actor.id,
                "NODO_LOGISTICO_GUARDADO",
                "DESTINO_LOGISTICO",
                nodo.id,
                "Nodo logístico guardado.",
            )

    def conectar(self, actor: Usuario, a: UUID, b: UUID, distancia: Decimal) -> None:
        with self.transaccion() as tx:
            actor_vigente(tx, actor, (RolUsuario.ADMINISTRADOR,))
            nodos, aristas = tx.logistica.red()
            try:
                self._grafo(nodos, aristas).conectar(a, b, distancia)
            except ValueError as error:
                raise PedidoInvalido(str(error)) from error
            origen, destino = sorted((a, b))
            id = tx.logistica.guardar_arista(
                AristaLogistica(uuid4(), origen, destino, distancia)
            )
            ServicioAuditoria.registrar(
                tx.auditoria,
                actor.id,
                "CONEXION_LOGISTICA_GUARDADA",
                "ARISTA_LOGISTICA",
                id,
                "Conexión logística guardada.",
            )

    def quitar_conexion(self, actor: Usuario, id: UUID) -> None:
        with self.transaccion() as tx:
            actor_vigente(tx, actor, (RolUsuario.ADMINISTRADOR,))
            if not tx.logistica.quitar_arista(id):
                raise RecursoInexistente
            ServicioAuditoria.registrar(
                tx.auditoria,
                actor.id,
                "CONEXION_LOGISTICA_RETIRADA",
                "ARISTA_LOGISTICA",
                id,
                "Conexión logística retirada.",
            )
