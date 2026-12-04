from datetime import date
from typing import Protocol
from uuid import UUID

from app.domain.entities.desembarque import Especie
from app.domain.entities.gestion import Pagina
from app.domain.entities.lotes import (
    Captura,
    Inventario,
    LotePesca,
    MovimientoInventario,
    OfertaCatalogo,
)


class RepositorioLotes(Protocol):
    def insertar(self, lote: LotePesca, inventario: Inventario) -> None: ...
    def obtener(
        self, id: UUID, propietario: UUID | None, *, bloquear: bool = False
    ) -> Captura | None: ...
    def guardar(self, lote: LotePesca, inventario: Inventario) -> None: ...
    def listar(
        self,
        propietario: UUID | None,
        embarcacion: UUID | None,
        pagina: int,
        tamano: int,
    ) -> Pagina[Captura]: ...
    def ofertas(self, fecha: date) -> list[OfertaCatalogo]: ...
    def especies_publicables(
        self, fecha: date, pagina: int, tamano: int
    ) -> Pagina[Especie]: ...
    def movimiento(self, movimiento: MovimientoInventario) -> None: ...
    def movimientos(
        self, inventario_id: UUID, pagina: int, tamano: int
    ) -> Pagina[MovimientoInventario]: ...
    def registrar_evento(self, id: UUID, contenido: dict[str, object]) -> None: ...
