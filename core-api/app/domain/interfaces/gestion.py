from typing import Protocol
from uuid import UUID

from app.domain.entities.gestion import Embarcacion, Pagina, RegistroAuditoria


class RepositorioEmbarcacion(Protocol):
    def guardar(self, embarcacion: Embarcacion, *, nueva: bool) -> None: ...
    def por_id(
        self, id: UUID, propietario: UUID | None, *, bloquear: bool = False
    ) -> Embarcacion | None: ...
    def listar(
        self, propietario: UUID | None, busqueda: str, pagina: int, tamano: int
    ) -> Pagina[Embarcacion]: ...


class RepositorioAuditoria(Protocol):
    def insertar(self, registro: RegistroAuditoria) -> None: ...
    def listar(self, pagina: int, tamano: int) -> Pagina[RegistroAuditoria]: ...
