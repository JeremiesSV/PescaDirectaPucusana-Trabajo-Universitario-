from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass
class NodoBorrador(Generic[T]):
    valor: T
    siguiente: "NodoBorrador[T] | None" = None


class PilaBorradoresPedido(Generic[T]):
    def __init__(self) -> None:
        self.cima: NodoBorrador[T] | None = None
        self.longitud = 0

    def apilar(self, cambio: T) -> None:
        self.cima = NodoBorrador(cambio, self.cima)
        self.longitud += 1

    def consultar_cima(self) -> T:
        if self.cima is None:
            raise IndexError("La pila está vacía.")
        return self.cima.valor

    def desapilar(self) -> T:
        valor = self.consultar_cima()
        assert self.cima is not None
        self.cima = self.cima.siguiente
        self.longitud -= 1
        return valor

    def esta_vacia(self) -> bool:
        return self.cima is None
