from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.domain.entities.gestion import RegistroAuditoria
from app.domain.interfaces.gestion import RepositorioAuditoria


class ServicioAuditoria:
    @staticmethod
    def registrar(
        repositorio: RepositorioAuditoria,
        actor: UUID,
        accion: str,
        tipo: str,
        entidad: UUID,
        descripcion: str,
    ) -> None:
        repositorio.insertar(
            RegistroAuditoria(
                uuid4(), actor, accion, tipo, entidad, descripcion, datetime.now(UTC)
            )
        )
