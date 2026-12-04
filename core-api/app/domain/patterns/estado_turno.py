from enum import StrEnum
from typing import ClassVar

from app.domain.errores import TransicionInvalida


class EstadoTurno(StrEnum):
    EN_ESPERA = "EN_ESPERA"
    ATRACADA = "ATRACADA"
    DESEMBARCANDO = "DESEMBARCANDO"
    DESEMBARQUE_FINALIZADO = "DESEMBARQUE_FINALIZADO"
    DESPACHADA = "DESPACHADA"


class EstadoOperativo:
    siguiente: ClassVar[EstadoTurno | None] = None

    def avanzar(self, destino: EstadoTurno) -> EstadoTurno:
        if destino != self.siguiente:
            raise TransicionInvalida
        return destino


class EnEspera(EstadoOperativo):
    siguiente = EstadoTurno.ATRACADA


class Atracada(EstadoOperativo):
    siguiente = EstadoTurno.DESEMBARCANDO


class Desembarcando(EstadoOperativo):
    siguiente = EstadoTurno.DESEMBARQUE_FINALIZADO


class DesembarqueFinalizado(EstadoOperativo):
    siguiente = EstadoTurno.DESPACHADA


class Despachada(EstadoOperativo):
    pass


ESTADOS: dict[EstadoTurno, EstadoOperativo] = {
    EstadoTurno.EN_ESPERA: EnEspera(),
    EstadoTurno.ATRACADA: Atracada(),
    EstadoTurno.DESEMBARCANDO: Desembarcando(),
    EstadoTurno.DESEMBARQUE_FINALIZADO: DesembarqueFinalizado(),
    EstadoTurno.DESPACHADA: Despachada(),
}
