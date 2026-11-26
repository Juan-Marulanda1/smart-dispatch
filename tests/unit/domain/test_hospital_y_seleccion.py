from datetime import datetime

import pytest

from domain.entidades.ambulancia import Ambulancia
from domain.entidades.emergencia import Emergencia
from domain.entidades.hospital import Hospital
from domain.errores import TransicionInvalidaError
from domain.estados.estados_ambulancia import EstadoAmbulanciaNombre as A, estado_ambulancia_desde_nombre
from domain.estados.estados_emergencia import EstadoEmergenciaNombre as E, estado_emergencia_desde_nombre
from domain.estrategias.seleccion_hospital import (
    HospitalMasCercanoConCama,
    HospitalMasCercanoConUCI,
    SinHospitalDestino,
    filtrar_por_especialidad,
)
from domain.value_objects import Especialidad, Gravedad, TipoAmbulancia, Ubicacion

AQUI = Ubicacion(4.8200, -75.6900)
AHORA = datetime(2026, 1, 1, 12)
G, P, C = Especialidad.GENERAL, Especialidad.PEDIATRIA, Especialidad.CARDIOLOGIA


def hosp(id, lat, camas=1, uci=0, esp=(G,), **kw):
    return Hospital(id, id, Ubicacion(lat, -75.6900), frozenset(esp), camas, uci, **kw)


def emg(gravedad=Gravedad.AMARILLO, especialidad=G, estado=E.RECIBIDA):
    return Emergencia(
        "EMG-1", "P", AQUI, gravedad, AHORA, especialidad_requerida=especialidad,
        estado=estado_emergencia_desde_nombre(estado),
    )


# --- Hospital -----------------------------------------------------------------

def test_reservar_y_liberar_cama_general():
    h = hosp("H", 4.82, camas=2)
    h.reservar_cama(requiere_uci=False)
    assert h.camas_disponibles == 1
    h.liberar_cama(requiere_uci=False)
    assert h.camas_disponibles == 2


def test_uci_y_camas_generales_son_inventarios_separados():
    h = hosp("H", 4.82, camas=2, uci=1)
    h.reservar_cama(requiere_uci=True)
    assert (h.camas_disponibles, h.camas_uci_disponibles) == (2, 0)


@pytest.mark.parametrize("uci", [False, True])
def test_reservar_sin_cama_lanza_error(uci):
    h = hosp("H", 4.82, camas=0, uci=0)
    with pytest.raises(TransicionInvalidaError):
        h.reservar_cama(requiere_uci=uci)


def test_liberar_mas_camas_que_la_capacidad_lanza_error():
    h = hosp("H", 4.82, camas=2, uci=1)
    with pytest.raises(TransicionInvalidaError):
        h.liberar_cama(requiere_uci=False)
    with pytest.raises(TransicionInvalidaError):
        h.liberar_cama(requiere_uci=True)


def test_capacidad_explicita_permite_liberar_en_hospital_lleno():
    h = hosp("H", 4.82, camas=0, capacidad_camas=3)
    h.liberar_cama(requiere_uci=False)
    assert h.camas_disponibles == 1


def test_gravedad_requiere_uci_solo_rojo():
    assert [g for g in Gravedad if g.requiere_uci] == [Gravedad.ROJO]


# --- Estrategias de selección --------------------------------------------------

def test_con_uci_elige_el_mas_cercano_que_tenga_uci_no_el_mas_cercano_a_secas():
    cerca_sin_uci = hosp("CERCA", 4.8201, camas=5, uci=0)
    lejos_con_uci = hosp("LEJOS", 4.8500, camas=5, uci=1)
    elegido = HospitalMasCercanoConUCI().seleccionar(emg(Gravedad.ROJO), [cerca_sin_uci, lejos_con_uci])
    assert elegido.id == "LEJOS"


def test_con_uci_devuelve_none_si_nadie_tiene_uci():
    assert HospitalMasCercanoConUCI().seleccionar(emg(Gravedad.ROJO), [hosp("H", 4.82, uci=0)]) is None


def test_con_cama_elige_el_mas_cercano_con_cama_y_ignora_el_lleno():
    lleno_cerca = hosp("LLENO", 4.8201, camas=0)
    libre_lejos = hosp("LIBRE", 4.8400, camas=1)
    assert HospitalMasCercanoConCama().seleccionar(emg(), [lleno_cerca, libre_lejos]).id == "LIBRE"


def test_con_cama_devuelve_none_si_todos_estan_llenos():
    assert HospitalMasCercanoConCama().seleccionar(emg(), [hosp("H", 4.82, camas=0)]) is None


def test_especialidad_pedida_gana_a_cercania():
    general_cerca = hosp("GENERAL", 4.8201, esp=(G,))
    pediatrico_lejos = hosp("PEDIATRICO", 4.8500, esp=(G, P))
    elegido = HospitalMasCercanoConCama().seleccionar(emg(especialidad=P), [general_cerca, pediatrico_lejos])
    assert elegido.id == "PEDIATRICO"


def test_si_la_especialidad_no_tiene_cama_se_usa_cualquiera_con_cama():
    general_cerca = hosp("GENERAL", 4.8201, camas=1, esp=(G,))
    pediatrico_lleno = hosp("PEDIATRICO", 4.8500, camas=0, esp=(G, P))
    elegido = HospitalMasCercanoConCama().seleccionar(emg(especialidad=P), [general_cerca, pediatrico_lleno])
    assert elegido.id == "GENERAL"


def test_filtrar_por_especialidad_sin_candidatos_devuelve_vacio():
    assert filtrar_por_especialidad(emg(), [hosp("H", 4.82, camas=0)], lambda h: h.tiene_cama(False)) == []


def test_null_object_devuelve_none_y_no_requiere_destino():
    estrategia = SinHospitalDestino()
    assert estrategia.seleccionar(emg(Gravedad.NEGRO), [hosp("H", 4.82, camas=9)]) is None
    assert estrategia.requiere_destino() is False
    assert HospitalMasCercanoConUCI().requiere_destino() is True


# --- Emergencia y ambulancia ---------------------------------------------------

def test_asignar_hospital_solo_estando_asignada():
    with pytest.raises(TransicionInvalidaError):
        emg(estado=E.RECIBIDA).asignar_hospital("H-1")
    asignada = emg(estado=E.ASIGNADA)
    asignada.asignar_hospital("H-1")
    assert asignada.hospital_destino_id == "H-1"


def test_no_se_puede_asignar_hospital_dos_veces():
    asignada = emg(estado=E.ASIGNADA)
    asignada.asignar_hospital("H-1")
    with pytest.raises(TransicionInvalidaError, match="ya tiene hospital"):
        asignada.asignar_hospital("H-2")


def _trasladando() -> Ambulancia:
    return Ambulancia(
        "AMB-X", TipoAmbulancia.BASICA, AQUI,
        estado=estado_ambulancia_desde_nombre(A.TRASLADANDO),
    )


def test_llegar_a_hospital_mueve_la_ambulancia_al_hospital():
    hospital = hosp("H", 4.9000)
    ambulancia = _trasladando()
    ambulancia.llegar_a_hospital(emg(estado=E.ASIGNADA), hospital)
    assert ambulancia.ubicacion == hospital.ubicacion
    assert ambulancia.estado.nombre is A.EN_HOSPITAL


def test_llegar_a_hospital_sin_destino_no_mueve_la_ambulancia():
    ambulancia = _trasladando()
    ambulancia.llegar_a_hospital(emg(estado=E.ASIGNADA), None)
    assert ambulancia.ubicacion == AQUI


def test_solo_en_escena_libera_la_cama_reservada():
    con_liberacion = [
        n for n in A if estado_ambulancia_desde_nombre(n).libera_cama_reservada()
    ]
    assert con_liberacion == [A.EN_ESCENA]
