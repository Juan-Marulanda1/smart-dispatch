from datetime import datetime

import pytest

from domain.entidades.ambulancia import Ambulancia
from domain.entidades.emergencia import Emergencia
from domain.errores import TransicionInvalidaError
from domain.estados.estados_ambulancia import (
    EstadoAmbulanciaNombre as A,
    estado_ambulancia_desde_nombre,
)
from domain.estados.estados_emergencia import (
    EstadoEmergenciaNombre as E,
    estado_emergencia_desde_nombre,
)
from domain.value_objects import Gravedad, TipoAmbulancia, Ubicacion

AHORA = datetime(2026, 1, 1, 12)

ACCIONES = {
    "asignar": lambda a, e: a.despachar("EMG-1"),
    "llegar_a_escena": lambda a, e: a.llegar_a_escena(),
    "iniciar_traslado": lambda a, e: a.iniciar_traslado(),
    "llegar_a_hospital": lambda a, e: a.llegar_a_hospital(e, None),
    "liberar": lambda a, e: a.liberar(e, AHORA),
    "enviar_a_mantenimiento": lambda a, e: a.enviar_a_mantenimiento(),
    "finalizar_mantenimiento": lambda a, e: a.finalizar_mantenimiento(),
}

# (estado, acción) -> estado resultante. Todo par ausente debe ser inválido.
VALIDAS = {
    (A.DISPONIBLE, "asignar"): A.EN_CAMINO,
    (A.DISPONIBLE, "enviar_a_mantenimiento"): A.EN_MANTENIMIENTO,
    (A.EN_CAMINO, "llegar_a_escena"): A.EN_ESCENA,
    (A.EN_ESCENA, "iniciar_traslado"): A.TRASLADANDO,
    (A.EN_ESCENA, "liberar"): A.DISPONIBLE,
    (A.TRASLADANDO, "llegar_a_hospital"): A.EN_HOSPITAL,
    (A.EN_HOSPITAL, "liberar"): A.DISPONIBLE,
    (A.EN_MANTENIMIENTO, "finalizar_mantenimiento"): A.DISPONIBLE,
}

# Estado en que debe estar la emergencia para que la transición sea válida.
EMERGENCIA_PREVIA = {A.EN_HOSPITAL: E.ATENDIDA}


def _emergencia(estado: E) -> Emergencia:
    return Emergencia(
        "EMG-1", "P", Ubicacion(4.8, -75.7), Gravedad.ROJO, AHORA,
        estado=estado_emergencia_desde_nombre(estado),
    )


def _ambulancia(estado: A) -> Ambulancia:
    return Ambulancia(
        "AMB-X", TipoAmbulancia.BASICA, Ubicacion(4.8, -75.7),
        estado=estado_ambulancia_desde_nombre(estado),
    )


@pytest.mark.parametrize("estado,accion", [(e, a) for e in A for a in ACCIONES])
def test_matriz_estado_x_transicion(estado, accion):
    ambulancia = _ambulancia(estado)
    emergencia = _emergencia(EMERGENCIA_PREVIA.get(estado, E.ASIGNADA))

    esperado = VALIDAS.get((estado, accion))
    if esperado is None:
        with pytest.raises(TransicionInvalidaError, match=f"AMB-X está {estado.value}"):
            ACCIONES[accion](ambulancia, emergencia)
        assert ambulancia.estado.nombre is estado
    else:
        ACCIONES[accion](ambulancia, emergencia)
        assert ambulancia.estado.nombre is esperado


def test_solo_disponible_permite_asignacion():
    permitidos = [n for n in A if estado_ambulancia_desde_nombre(n).permite_asignacion()]
    assert permitidos == [A.DISPONIBLE]


def test_factory_reconstruye_cada_estado():
    for nombre in A:
        assert estado_ambulancia_desde_nombre(nombre).nombre is nombre


def test_despachar_guarda_y_liberar_limpia_emergencia_asignada():
    amb = _ambulancia(A.DISPONIBLE)
    amb.despachar("EMG-1")
    assert amb.emergencia_asignada_id == "EMG-1"
    amb.llegar_a_escena()
    amb.liberar(_emergencia(E.ASIGNADA), AHORA)
    assert amb.emergencia_asignada_id is None


@pytest.mark.parametrize("estado_amb,estado_emg", [(A.EN_HOSPITAL, E.ATENDIDA), (A.EN_ESCENA, E.ASIGNADA)])
def test_liberar_cierra_la_emergencia(estado_amb, estado_emg):
    emg = _emergencia(estado_emg)
    _ambulancia(estado_amb).liberar(emg, AHORA)
    assert emg.estado.nombre is E.CERRADA
    assert emg.cerrada_en == AHORA


def test_llegar_a_hospital_marca_emergencia_atendida():
    emg = _emergencia(E.ASIGNADA)
    _ambulancia(A.TRASLADANDO).llegar_a_hospital(emg)
    assert emg.estado.nombre is E.ATENDIDA
