from domain.value_objects import Ubicacion


def test_mover_hacia_avanza_sin_pasarse():
    origen, destino = Ubicacion(4.80, -75.70), Ubicacion(4.82, -75.70)
    medio = origen.mover_hacia(destino, origen.distancia_km(destino) / 2)
    assert medio.latitud == 4.81 or abs(medio.latitud - 4.81) < 1e-9


def test_mover_hacia_llega_exacto_al_destino_si_alcanza():
    origen, destino = Ubicacion(4.80, -75.70), Ubicacion(4.82, -75.69)
    assert origen.mover_hacia(destino, 999.0) == destino
