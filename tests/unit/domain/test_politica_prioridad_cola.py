from datetime import datetime, timedelta

from domain.entidades.emergencia import Emergencia
from domain.politicas.prioridad_cola import PoliticaPrioridadCola
from domain.value_objects import Gravedad, Ubicacion

T0 = datetime(2026, 1, 1, 12)


def emg(id, gravedad, minutos):
    return Emergencia(id, "P", Ubicacion(4.8, -75.7), gravedad, T0 + timedelta(minutes=minutos))


def ids(lista):
    return [e.id for e in lista]


def test_ordena_por_gravedad():
    pendientes = [emg("A", Gravedad.AMARILLO, 0), emg("R", Gravedad.ROJO, 5), emg("V", Gravedad.VERDE, 0)]
    assert ids(PoliticaPrioridadCola().ordenar(pendientes)) == ["R", "A", "V"]


def test_desempata_por_antiguedad():
    pendientes = [emg("NUEVA", Gravedad.ROJO, 10), emg("VIEJA", Gravedad.ROJO, 1)]
    assert ids(PoliticaPrioridadCola().ordenar(pendientes)) == ["VIEJA", "NUEVA"]


def test_gravedad_pesa_mas_que_antiguedad():
    pendientes = [emg("VIEJA_AMARILLA", Gravedad.AMARILLO, 0), emg("NUEVA_ROJA", Gravedad.ROJO, 60)]
    assert ids(PoliticaPrioridadCola().ordenar(pendientes))[0] == "NUEVA_ROJA"


def test_no_muta_la_lista_original_y_acepta_vacia():
    original = [emg("B", Gravedad.AMARILLO, 0), emg("A", Gravedad.ROJO, 0)]
    PoliticaPrioridadCola().ordenar(original)
    assert ids(original) == ["B", "A"]
    assert PoliticaPrioridadCola().ordenar([]) == []
