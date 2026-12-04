from collections.abc import Iterator
from decimal import Decimal
from heapq import heappop, heappush
from uuid import UUID

from app.domain.structures.cola_turnos import ColaTurnosFIFO


class GrafoLogistico:
    """Red de conexiones bidireccionales con distancias en kilómetros."""

    def __init__(self) -> None:
        self._adyacencia: dict[UUID, dict[UUID, Decimal]] = {}

    def agregar_nodo(self, nodo: UUID) -> None:
        self._adyacencia.setdefault(nodo, {})

    def conectar(self, origen: UUID, destino: UUID, distancia: Decimal) -> None:
        if origen not in self._adyacencia or destino not in self._adyacencia:
            raise ValueError("Ambos nodos deben existir.")
        if origen == destino or not distancia.is_finite() or distancia < 0:
            raise ValueError("La conexión o su distancia es inválida.")
        self._adyacencia[origen][destino] = distancia
        self._adyacencia[destino][origen] = distancia

    def bfs(self, origen: UUID) -> Iterator[UUID]:
        if origen not in self._adyacencia:
            return
        visitados = {origen}
        pendientes: ColaTurnosFIFO[UUID] = ColaTurnosFIFO()
        pendientes.encolar(origen)
        while not pendientes.esta_vacia():
            nodo = pendientes.desencolar()
            yield nodo
            for vecino in self._adyacencia[nodo]:
                if vecino not in visitados:
                    visitados.add(vecino)
                    pendientes.encolar(vecino)

    def dfs(self, origen: UUID) -> Iterator[UUID]:
        if origen not in self._adyacencia:
            return
        visitados: set[UUID] = set()
        pendientes = [origen]
        while pendientes:
            nodo = pendientes.pop()
            if nodo in visitados:
                continue
            visitados.add(nodo)
            yield nodo
            pendientes.extend(reversed(self._adyacencia[nodo]))

    def dijkstra(
        self, origen: UUID, destino: UUID
    ) -> tuple[list[UUID], Decimal] | None:
        if origen not in self._adyacencia or destino not in self._adyacencia:
            return None
        distancias = {origen: Decimal(0)}
        anteriores: dict[UUID, UUID] = {}
        pendientes = [(Decimal(0), origen)]
        while pendientes:
            distancia, nodo = heappop(pendientes)
            if distancia != distancias[nodo]:
                continue
            if nodo == destino:
                ruta = [destino]
                while ruta[-1] != origen:
                    ruta.append(anteriores[ruta[-1]])
                return list(reversed(ruta)), distancia
            for vecino, peso in self._adyacencia[nodo].items():
                candidata = distancia + peso
                if vecino not in distancias or candidata < distancias[vecino]:
                    anteriores[vecino] = nodo
                    distancias[vecino] = candidata
                    heappush(pendientes, (candidata, vecino))
        return None
