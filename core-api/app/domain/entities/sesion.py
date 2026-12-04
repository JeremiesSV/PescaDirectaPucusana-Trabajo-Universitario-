from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class Sesion:
    id: UUID
    usuario_id: UUID
    refresh_token_hash: str = field(repr=False)
    fecha_creacion: datetime
    fecha_expiracion: datetime
    fecha_revocacion: datetime | None = None
    motivo_revocacion: str | None = None
    agente_usuario: str | None = None
    refresh_hashes_usados: tuple[str, ...] = field(default=(), repr=False)

    def vigente(self, ahora: datetime) -> bool:
        return self.fecha_revocacion is None and ahora < self.fecha_expiracion
