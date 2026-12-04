from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal, Protocol
from uuid import UUID

from app.domain.entities.usuario import Usuario

Seccion = Literal["capturas", "inventario", "pedidos", "ventas"]
Valor = str | int | Decimal | datetime | UUID | None
Fila = dict[str, Valor]


@dataclass(frozen=True)
class FiltrosReporte:
    desde: datetime | None
    hasta: datetime | None
    especie: UUID | None
    estado: str | None
    busqueda: str
    pagina: int
    tamano: int


@dataclass(frozen=True)
class Reporte:
    items: list[Fila]
    total: int
    indicadores: dict[str, Decimal | int]
    grupos: list[Fila]
    pagina: int
    tamano: int


class RepositorioReportes(Protocol):
    def consultar(
        self, actor: Usuario, seccion: Seccion, filtros: FiltrosReporte
    ) -> Reporte: ...
    def traza_lote(
        self, actor: Usuario, id: UUID, pedido: UUID | None
    ) -> dict[str, object]: ...
    def traza_pedido(self, actor: Usuario, id: UUID) -> dict[str, object]: ...
