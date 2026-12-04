"""Medir el AVL real con ofertas sintéticas preconstruidas, sin usar la base."""

import gc
import json
import random
import statistics
import tracemalloc
from decimal import Decimal
from time import perf_counter
from uuid import UUID

from app.domain.entities.lotes import OfertaCatalogo
from app.domain.structures.indice_catalogo_avl import IndiceCatalogoAVL


def construir(ofertas: list[OfertaCatalogo]) -> IndiceCatalogoAVL:
    indice = IndiceCatalogoAVL()
    for oferta in ofertas:
        indice.insertar(oferta)
    return indice


def medir(n: int) -> dict[str, int | float]:
    generador = random.Random(608)
    ofertas = [
        OfertaCatalogo(
            UUID(int=i + 1),
            "Sintética",
            "Demostración",
            Decimal(generador.randrange(1, 20000)) / 100,
            Decimal(1),
            None,
        )
        for i in range(n)
    ]
    tiempos, consultas = [], []
    altura = 0
    for _ in range(5):
        gc.collect()
        reloj = perf_counter()
        indice = construir(ofertas)
        tiempos.append((perf_counter() - reloj) * 1000)
        assert indice.raiz
        altura = indice.raiz.altura
        reloj = perf_counter()
        assert len(list(indice.buscar())) == n
        consultas.append((perf_counter() - reloj) * 1000)
        del indice
    gc.collect()
    tracemalloc.start()
    indice = construir(ofertas)
    assert indice.raiz is not None
    _, pico = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {
        "n": n,
        "altura": altura,
        "reconstruccion_mediana_ms": round(statistics.median(tiempos), 2),
        "recorrido_completo_mediana_ms": round(statistics.median(consultas), 2),
        "pico_indice_mib": round(pico / 1024**2, 3),
    }


if __name__ == "__main__":
    print(json.dumps([medir(n) for n in (100, 1000, 10000, 50000)]))
