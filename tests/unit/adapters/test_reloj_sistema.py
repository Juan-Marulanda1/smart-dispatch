"""El reloj real es el único adaptador que lee datetime.now(); el resto del
sistema solo ve RelojPort, por eso los tests usan RelojFijo."""
from datetime import datetime

from adapters.salida.reloj_sistema import RelojSistemaAdapter
from domain.puertos.salida import RelojPort


def test_implementa_el_puerto_de_reloj():
    assert isinstance(RelojSistemaAdapter(), RelojPort)


def test_devuelve_la_hora_actual():
    antes = datetime.now()
    instante = RelojSistemaAdapter().ahora()
    despues = datetime.now()
    assert isinstance(instante, datetime)
    assert antes <= instante <= despues


def test_el_tiempo_no_retrocede_entre_lecturas():
    reloj = RelojSistemaAdapter()
    primera = reloj.ahora()
    assert reloj.ahora() >= primera
