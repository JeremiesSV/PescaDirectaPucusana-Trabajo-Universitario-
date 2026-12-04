from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from app.domain.entities.lotes import OfertaCatalogo

Clave = tuple[Decimal, UUID]


@dataclass
class NodoAVL:
    oferta: OfertaCatalogo
    izquierda: "NodoAVL | None" = None
    derecha: "NodoAVL | None" = None
    altura: int = 1

    @property
    def clave(self) -> Clave:
        return self.oferta.precio_kg, self.oferta.id


def _altura(nodo: NodoAVL | None) -> int:
    return nodo.altura if nodo else 0


def _actualizar(nodo: NodoAVL) -> None:
    nodo.altura = max(_altura(nodo.izquierda), _altura(nodo.derecha)) + 1


def _rotar_derecha(nodo: NodoAVL) -> NodoAVL:
    nueva = nodo.izquierda
    assert nueva is not None
    nodo.izquierda, nueva.derecha = nueva.derecha, nodo
    _actualizar(nodo)
    _actualizar(nueva)
    return nueva


def _rotar_izquierda(nodo: NodoAVL) -> NodoAVL:
    nueva = nodo.derecha
    assert nueva is not None
    nodo.derecha, nueva.izquierda = nueva.izquierda, nodo
    _actualizar(nodo)
    _actualizar(nueva)
    return nueva


class IndiceCatalogoAVL:
    def __init__(self) -> None:
        self.raiz: NodoAVL | None = None

    def insertar(self, oferta: OfertaCatalogo) -> None:
        self.raiz = self._insertar(self.raiz, oferta)

    def _insertar(self, nodo: NodoAVL | None, oferta: OfertaCatalogo) -> NodoAVL:
        if nodo is None:
            return NodoAVL(oferta)
        clave = (oferta.precio_kg, oferta.id)
        if clave == nodo.clave:
            nodo.oferta = oferta
            return nodo
        if clave < nodo.clave:
            nodo.izquierda = self._insertar(nodo.izquierda, oferta)
        else:
            nodo.derecha = self._insertar(nodo.derecha, oferta)
        _actualizar(nodo)
        balance = _altura(nodo.izquierda) - _altura(nodo.derecha)
        if balance > 1:
            assert nodo.izquierda is not None
            if clave > nodo.izquierda.clave:
                nodo.izquierda = _rotar_izquierda(nodo.izquierda)
            return _rotar_derecha(nodo)
        if balance < -1:
            assert nodo.derecha is not None
            if clave < nodo.derecha.clave:
                nodo.derecha = _rotar_derecha(nodo.derecha)
            return _rotar_izquierda(nodo)
        return nodo

    def buscar(
        self, minimo: Decimal | None = None, maximo: Decimal | None = None
    ) -> Iterator[OfertaCatalogo]:
        def recorrer(nodo: NodoAVL | None) -> Iterator[OfertaCatalogo]:
            if nodo is None:
                return
            precio = nodo.oferta.precio_kg
            if minimo is None or precio >= minimo:
                yield from recorrer(nodo.izquierda)
            if (minimo is None or precio >= minimo) and (
                maximo is None or precio <= maximo
            ):
                yield nodo.oferta
            if maximo is None or precio <= maximo:
                yield from recorrer(nodo.derecha)

        return recorrer(self.raiz)
