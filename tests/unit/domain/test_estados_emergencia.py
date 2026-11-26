from datetime import datetime

import pytest

from domain.entidades.emergencia import Emergencia
from domain.errores import TransicionInvalidaError
from domain.estados.estados_emergencia import (
    EstadoEmergenciaNombre as E,
    estado_emergencia_desde_nombre,
)
from domain.value_objects import Gravedad, Ubicacion

AHORA = datetime(2026, 1, 1, 12)

ACCIONES = {
    "poner_en_espera": lambda e: e.poner_en_espera(),
    "asignar": lambda e: e.asignar("AMB-1", AHORA),
    "marcar_atendida": lambda e: e.marcar_atendida(),
    "cerrar": lambda e: e.cerrar(AHORA),
    "cancelar": lambda e: e.cancelar(),
}

VALIDAS = {
    (E.RECIBIDA, "poner_en_espera"): E.EN_ESPERA,
    (E.RECIBIDA, "asignar"): E.ASIGNADA,
    (E.RECIBIDA, "cancelar"): E.CANCELADA,
    (E.EN_ESPERA, "asignar"): E.ASIGNADA,
    (E.EN_ESPERA, "cancelar"): E.CANCELADA,
    (E.ASIGNADA, "marcar_atendida"): E.ATENDIDA,
    (E.ATENDIDA, "cerrar"): E.CERRADA,
}


def _emergencia(estado: E = E.RECIBIDA) -> Emergencia:
    return Emergencia(
        "EMG-1", "P", Ubicacion(4.8, -75.7), Gravedad.ROJO, AHORA,
        estado=estado_emergencia_desde_nombre(estado),
    )


@pytest.mark.parametrize("estado,accion", [(e, a) for e in E for a in ACCIONES])
def test_matriz_estado_x_transicion(estado, accion):
    emg = _emergencia(estado)
    esperado = VALIDAS.get((estado, accion))
    if esperado is None:
        with pytest.raises(TransicionInvalidaError, match=f"EMG-1 está {estado.value}"):
            ACCIONES[accion](emg)
        assert emg.estado.nombre is estado
    else:
        ACCIONES[accion](emg)
        assert emg.estado.nombre is esperado


def test_asignar_y_cerrar_registran_marcas_de_tiempo():
    emg = _emergencia()
    emg.asignar("AMB-1", AHORA)
    assert (emg.ambulancia_id, emg.asignada_en) == ("AMB-1", AHORA)
    emg.marcar_atendida()
    emg.cerrar(AHORA)
    assert emg.cerrada_en == AHORA


def test_transicion_invalida_no_modifica_campos():
    emg = _emergencia()
    with pytest.raises(TransicionInvalidaError):
        emg.cerrar(AHORA)
    assert emg.cerrada_en is None
