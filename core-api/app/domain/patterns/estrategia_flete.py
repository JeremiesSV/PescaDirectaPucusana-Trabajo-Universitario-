from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from app.domain.entities.pedidos import moneda


class EstrategiaCalculoFlete(Protocol):
    def calcular(self, peso: Decimal, distancia: Decimal) -> Decimal: ...


@dataclass(frozen=True)
class FletePorDistanciaYPeso:
    base: Decimal
    por_km: Decimal
    por_kg: Decimal

    def calcular(self, peso: Decimal, distancia: Decimal) -> Decimal:
        return moneda(self.base + self.por_km * distancia + self.por_kg * peso)


@dataclass(frozen=True)
class FleteFijo:
    base: Decimal

    def calcular(self, peso: Decimal, distancia: Decimal) -> Decimal:
        return moneda(self.base)


@dataclass(frozen=True)
class ServicioFlete:
    zonas: dict[str, tuple[Decimal, EstrategiaCalculoFlete]]

    def estimar(
        self, zona: str, peso: Decimal, distancia_ruta: Decimal | None = None
    ) -> Decimal | None:
        parametros = self.zonas.get(zona)
        if parametros is None:
            return None
        distancia, estrategia = parametros
        return estrategia.calcular(
            peso, distancia if distancia_ruta is None else distancia_ruta
        )
