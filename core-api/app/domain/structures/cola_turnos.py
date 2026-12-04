from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass
class NodoCola(Generic[T]):
    valor: T
    siguiente: "NodoCola[T] | None" = None


class ColaTurnosFIFO(Generic[T]):
    def __init__(self) -> None:
        self.frente: NodoCola[T] | None = None
        self.final: NodoCola[T] | None = None
        self.longitud = 0

    def encolar(self, valor: T) -> None:
        nodo = NodoCola(valor)
        if self.final is None:
            self.frente = nodo
        else:
            self.final.siguiente = nodo
        self.final = nodo
        self.longitud += 1

    def desencolar(self) -> T:
        if self.frente is None:
            raise IndexError("La cola está vacía.")
        anterior = self.frente
        self.frente = anterior.siguiente
        self.longitud -= 1
        if self.frente is None:
            self.final = None
        return anterior.valor

    def consultar_frente(self) -> T:
        if self.frente is None:
            raise IndexError("La cola está vacía.")
        return self.frente.valor

    def esta_vacia(self) -> bool:
        return self.frente is None
