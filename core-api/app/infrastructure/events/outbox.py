from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.infrastructure.database.modelos import RegistroOutboxORM


class PublicadorOutbox:
    def __init__(self, bd: Session) -> None:
        self.bd = bd

    def registrar(self, id: UUID, contenido: dict[str, object]) -> None:
        self.bd.add(RegistroOutboxORM(id=uuid4(), evento_id=id, contenido=contenido))
