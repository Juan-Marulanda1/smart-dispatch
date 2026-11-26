import pytest

from domain.entidades.ambulancia import Ambulancia
from domain.errores import TransicionInvalidaError
from domain.estados.estados_ambulancia import EstadoAmbulanciaNombre
from domain.value_objects import TipoAmbulancia, Ubicacion


@pytest.fixture
def ambulancia() -> Ambulancia:
    return Ambulancia("AMB-X", TipoAmbulancia.BASICA, Ubicacion(4.8, -75.7))


def test_nace_disponible(ambulancia):
    assert ambulancia.esta_disponible()
    assert ambulancia.estado.nombre is EstadoAmbulanciaNombre.DISPONIBLE


def test_despachar_pasa_a_en_camino_y_guarda_emergencia(ambulancia):
    ambulancia.despachar("EMG-1")
    assert ambulancia.estado.nombre is EstadoAmbulanciaNombre.EN_CAMINO
    assert ambulancia.emergencia_asignada_id == "EMG-1"
    assert not ambulancia.esta_disponible()


def test_despachar_ocupada_es_invalido(ambulancia):
    ambulancia.despachar("EMG-1")
    with pytest.raises(TransicionInvalidaError, match="AMB-X está EN_CAMINO"):
        ambulancia.despachar("EMG-2")
    assert ambulancia.emergencia_asignada_id == "EMG-1"


def test_liberar_vuelve_a_disponible_y_limpia_emergencia(ambulancia):
    ambulancia.despachar("EMG-1")
    ambulancia.finalizar_servicio()
    assert ambulancia.esta_disponible()
    assert ambulancia.emergencia_asignada_id is None


def test_liberar_disponible_es_invalido(ambulancia):
    with pytest.raises(TransicionInvalidaError):
        ambulancia.finalizar_servicio()
