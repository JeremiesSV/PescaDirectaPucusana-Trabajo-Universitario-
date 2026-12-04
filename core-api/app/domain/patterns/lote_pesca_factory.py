from abc import ABC, abstractmethod
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from app.domain.entities.lotes import EstadoLote, Inventario, LotePesca
from app.domain.errores import CantidadInvalida


class CreadorLotePesca(ABC):
    def registrar(
        self,
        desembarque: UUID,
        especie: UUID,
        pescador: UUID,
        peso: Decimal,
        precio: Decimal,
    ) -> tuple[LotePesca, Inventario]:
        if not peso.is_finite() or not precio.is_finite() or peso <= 0 or precio <= 0:
            raise CantidadInvalida
        lote = self.crear_lote(desembarque, especie, pescador, peso, precio)
        return lote, Inventario(uuid4(), lote.id, peso, Decimal(0))

    @abstractmethod
    def crear_lote(
        self,
        desembarque: UUID,
        especie: UUID,
        pescador: UUID,
        peso: Decimal,
        precio: Decimal,
    ) -> LotePesca: ...


class LotePescaFactory(CreadorLotePesca):
    def crear_lote(
        self,
        desembarque: UUID,
        especie: UUID,
        pescador: UUID,
        peso: Decimal,
        precio: Decimal,
    ) -> LotePesca:
        return LotePesca(
            uuid4(),
            desembarque,
            especie,
            pescador,
            peso,
            precio,
            EstadoLote.REGISTRADO,
            datetime.now(UTC),
        )
