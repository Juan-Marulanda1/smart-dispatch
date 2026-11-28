from datetime import datetime, timedelta

from adapters.salida.reloj_simulado import RelojSimuladoAdapter
from domain.puertos.salida import RelojAvanzablePort


def test_solo_avanza_cuando_se_le_pide():
    inicio = datetime(2026, 1, 1, 8, 0, 0)
    reloj = RelojSimuladoAdapter(inicio)
    assert isinstance(reloj, RelojAvanzablePort)
    assert reloj.ahora() == inicio
    reloj.avanzar(90)
    assert reloj.ahora() == inicio + timedelta(seconds=90)


def test_sin_inicio_usa_la_hora_actual():
    assert isinstance(RelojSimuladoAdapter().ahora(), datetime)
