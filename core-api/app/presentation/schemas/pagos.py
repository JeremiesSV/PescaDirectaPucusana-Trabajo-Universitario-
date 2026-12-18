from pydantic import BaseModel, ConfigDict

from app.domain.entities.pagos import MetodoPago


class DeclaracionPago(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metodo: MetodoPago
