import pytest

from app.domain.errores import TransicionInvalida
from app.domain.patterns.estado_turno import ESTADOS, EstadoTurno
from app.domain.structures.cola_turnos import ColaTurnosFIFO


def test_cola_fifo_enlaces_y_reutilizacion() -> None:
    cola: ColaTurnosFIFO[int] = ColaTurnosFIFO()
    assert cola.esta_vacia()
    with pytest.raises(IndexError):
        cola.consultar_frente()
    with pytest.raises(IndexError):
        cola.desencolar()
    cola.encolar(0)
    frente = cola.frente
    for i in range(1, 1000):
        anterior = cola.final
        cola.encolar(i)
        assert (
            anterior is not None
            and anterior.siguiente is cola.final
            and cola.frente is frente
        )
    assert cola.longitud == 1000
    for i in range(1000):
        assert cola.consultar_frente() == i
        assert cola.frente is not None
        siguiente = cola.frente.siguiente
        assert cola.desencolar() == i and cola.frente is siguiente
    assert cola.esta_vacia() and cola.final is None and cola.longitud == 0
    cola.encolar(1)
    assert cola.frente is cola.final and cola.desencolar() == 1


@pytest.mark.parametrize("actual", list(EstadoTurno))
def test_state_solo_admite_el_siguiente_estado(actual: EstadoTurno) -> None:
    secuencia = list(EstadoTurno)
    indice = secuencia.index(actual)
    for i, destino in enumerate(secuencia):
        if i == indice + 1:
            assert ESTADOS[actual].avanzar(destino) == destino
        else:
            with pytest.raises(TransicionInvalida):
                ESTADOS[actual].avanzar(destino)
