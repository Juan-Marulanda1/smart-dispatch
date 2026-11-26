import pytest

from domain.errores import DatosInvalidosError
from domain.value_objects import Gravedad, Ubicacion


def test_distancia_a_si_misma_es_cero():
    u = Ubicacion(4.8133, -75.6961)
    assert u.distancia_km(u) == 0


def test_distancia_pereira_dosquebradas():
    pereira = Ubicacion(4.8133, -75.6961)
    dosquebradas = Ubicacion(4.8394, -75.6700)
    assert 4 <= pereira.distancia_km(dosquebradas) <= 6


def test_distancia_es_simetrica():
    a, b = Ubicacion(4.8, -75.7), Ubicacion(4.9, -75.6)
    assert a.distancia_km(b) == pytest.approx(b.distancia_km(a))


@pytest.mark.parametrize("lat,lon", [(91, 0), (-91, 0), (0, 181), (0, -181)])
def test_rangos_invalidos(lat, lon):
    with pytest.raises(DatosInvalidosError):
        Ubicacion(lat, lon)


def test_prioridad_de_gravedad():
    assert Gravedad.ROJO.prioridad < Gravedad.AMARILLO.prioridad
