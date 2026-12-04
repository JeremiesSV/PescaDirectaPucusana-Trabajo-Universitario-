from decimal import Decimal
from uuid import UUID

import pytest

from app.domain.patterns.estrategia_flete import (
    FleteFijo,
    FletePorDistanciaYPeso,
    ServicioFlete,
)
from app.domain.structures.grafo_logistico import GrafoLogistico


def test_recorridos_y_camino_minimo() -> None:
    a, b, c, d, aislado = (UUID(int=i) for i in range(1, 6))
    grafo = GrafoLogistico()
    for nodo in (a, b, c, d, aislado):
        grafo.agregar_nodo(nodo)
    for origen, destino, peso in ((a, b, 10), (a, c, 1), (b, d, 1), (c, d, 0)):
        grafo.conectar(origen, destino, Decimal(peso))
    assert list(grafo.bfs(a)) == [a, b, c, d]
    assert list(grafo.dfs(a)) == [a, b, d, c]
    assert grafo.dijkstra(a, b) == ([a, c, d, b], Decimal(2))
    assert grafo.dijkstra(b, a) == ([b, d, c, a], Decimal(2))
    assert grafo.dijkstra(a, aislado) is None
    assert grafo.dijkstra(a, a) == ([a], Decimal(0))


@pytest.mark.parametrize("peso", ["-1", "NaN", "Infinity"])
def test_rechaza_distancias_invalidas(peso: str) -> None:
    a, b = UUID(int=1), UUID(int=2)
    grafo = GrafoLogistico()
    grafo.agregar_nodo(a)
    grafo.agregar_nodo(b)
    with pytest.raises(ValueError):
        grafo.conectar(a, b, Decimal(peso))
    with pytest.raises(ValueError):
        grafo.conectar(a, a, Decimal(1))
    with pytest.raises(ValueError):
        grafo.conectar(a, UUID(int=3), Decimal(1))


def test_estrategias_aplican_distancia_del_grafo_y_flete_fijo() -> None:
    servicio = ServicioFlete(
        {
            "Lima Sur": (
                Decimal(99),
                FletePorDistanciaYPeso(Decimal(12), Decimal(".75"), Decimal(".25")),
            ),
            "Otra zona": (Decimal(90), FleteFijo(Decimal(20))),
        }
    )
    assert servicio.estimar("Lima Sur", Decimal(3), Decimal(38)) == Decimal("41.25")
    assert servicio.estimar("Lima Sur", Decimal(3), Decimal(0)) == Decimal("12.75")
    assert servicio.estimar("Otra zona", Decimal(3), Decimal(38)) == Decimal("20.00")
    assert servicio.estimar("Sin tarifa", Decimal(3)) is None
