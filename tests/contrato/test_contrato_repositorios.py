from datetime import datetime

import pytest

from domain.entidades.ambulancia import Ambulancia
from domain.entidades.emergencia import Emergencia
from domain.entidades.hospital import Hospital
from domain.errores import RecursoNoEncontradoError
from domain.estados.estados_ambulancia import (
    EstadoAmbulanciaNombre as A,
    estado_ambulancia_desde_nombre,
)
from domain.estados.estados_emergencia import (
    EstadoEmergenciaNombre as E,
    estado_emergencia_desde_nombre,
)
from domain.value_objects import (
    Especialidad,
    Gravedad,
    NivelConsciencia,
    OrigenTriaje,
    SignosVitales,
    TipoAmbulancia,
    Ubicacion,
)

T0 = datetime(2026, 3, 1, 10, 30, 15)


def amb(id="AMB-1", estado=A.DISPONIBLE, lat=4.81, emergencia=None):
    return Ambulancia(
        id, TipoAmbulancia.MEDICALIZADA, Ubicacion(lat, -75.69),
        estado=estado_ambulancia_desde_nombre(estado), emergencia_asignada_id=emergencia,
    )


def emg(id="EMG-0001", estado=E.RECIBIDA, **kw):
    return Emergencia(
        id, "Ana", Ubicacion(4.82, -75.70), Gravedad.ROJO, T0,
        estado=estado_emergencia_desde_nombre(estado), **kw,
    )


# --- Ambulancias --------------------------------------------------------------

def test_ambulancia_ida_y_vuelta_conserva_todos_los_campos(ambulancias):
    original = amb(estado=A.TRASLADANDO, emergencia="EMG-0001")
    ambulancias.guardar(original)
    leida = ambulancias.obtener("AMB-1")
    assert leida.id == original.id and leida.tipo is original.tipo
    assert leida.ubicacion == original.ubicacion
    assert leida.estado.nombre is A.TRASLADANDO
    assert leida.emergencia_asignada_id == "EMG-0001"


def test_ambulancia_inexistente_lanza_recurso_no_encontrado(ambulancias):
    with pytest.raises(RecursoNoEncontradoError):
        ambulancias.obtener("AMB-999")


def test_ambulancia_guardar_sobrescribe_y_conserva_el_orden(ambulancias):
    ambulancias.guardar(amb("A"))
    ambulancias.guardar(amb("B"))
    ambulancias.guardar(amb("A", estado=A.EN_ESCENA))
    assert [a.id for a in ambulancias.listar()] == ["A", "B"]
    assert ambulancias.obtener("A").estado.nombre is A.EN_ESCENA


def test_ambulancia_listar_disponibles(ambulancias):
    ambulancias.guardar(amb("LIBRE"))
    ambulancias.guardar(amb("OCUPADA", estado=A.EN_CAMINO))
    ambulancias.guardar(amb("TALLER", estado=A.EN_MANTENIMIENTO))
    assert [a.id for a in ambulancias.listar_disponibles()] == ["LIBRE"]


def test_ambulancia_devuelve_copias_no_referencias(ambulancias):
    ambulancias.guardar(amb())
    ambulancias.obtener("AMB-1").despachar("EMG-X")  # mutar la copia no debe afectar lo guardado
    assert ambulancias.obtener("AMB-1").esta_disponible()


# --- Emergencias --------------------------------------------------------------

def test_emergencia_minima_ida_y_vuelta(emergencias):
    emergencias.guardar(emg())
    e = emergencias.obtener("EMG-0001")
    assert e.paciente == "Ana" and e.gravedad is Gravedad.ROJO
    assert e.recibida_en == T0 and e.ubicacion == Ubicacion(4.82, -75.70)
    assert e.estado.nombre is E.RECIBIDA
    assert (e.ambulancia_id, e.asignada_en, e.cerrada_en, e.signos_vitales) == (None, None, None, None)
    assert e.origen_triaje is None and e.hospital_destino_id is None
    assert e.especialidad_requerida is Especialidad.GENERAL and e.requiere_uci is False


def test_emergencia_completa_ida_y_vuelta(emergencias):
    signos = SignosVitales(True, 95, 88, NivelConsciencia.VERBAL, sangrado_activo=True, puede_caminar=False)
    original = emg(
        estado=E.ATENDIDA, ambulancia_id="AMB-1", asignada_en=T0, cerrada_en=T0,
        signos_vitales=signos, motivo_triaje="SpO2 88% < 90%", origen_triaje=OrigenTriaje.AUTOMATICO,
        especialidad_requerida=Especialidad.CARDIOLOGIA, hospital_destino_id="HOS-1", requiere_uci=True,
    )
    emergencias.guardar(original)
    e = emergencias.obtener("EMG-0001")
    assert e.signos_vitales == signos
    assert e.estado.nombre is E.ATENDIDA
    assert (e.ambulancia_id, e.asignada_en, e.cerrada_en) == ("AMB-1", T0, T0)
    assert e.motivo_triaje == "SpO2 88% < 90%" and e.origen_triaje is OrigenTriaje.AUTOMATICO
    assert e.especialidad_requerida is Especialidad.CARDIOLOGIA
    assert e.hospital_destino_id == "HOS-1" and e.requiere_uci is True


def test_emergencia_inexistente_lanza_recurso_no_encontrado(emergencias):
    with pytest.raises(RecursoNoEncontradoError):
        emergencias.obtener("EMG-9999")


def test_emergencia_listar_y_listar_en_espera(emergencias):
    emergencias.guardar(emg("EMG-0001", estado=E.EN_ESPERA))
    emergencias.guardar(emg("EMG-0002", estado=E.ASIGNADA))
    emergencias.guardar(emg("EMG-0003", estado=E.EN_ESPERA))
    assert [e.id for e in emergencias.listar()] == ["EMG-0001", "EMG-0002", "EMG-0003"]
    assert [e.id for e in emergencias.listar_en_espera()] == ["EMG-0001", "EMG-0003"]


def test_emergencia_guardar_actualiza_el_estado(emergencias):
    e = emg(estado=E.EN_ESPERA)
    emergencias.guardar(e)
    e.asignar("AMB-1", T0)
    emergencias.guardar(e)
    assert emergencias.listar_en_espera() == []
    assert emergencias.obtener("EMG-0001").estado.nombre is E.ASIGNADA


def test_emergencia_devuelve_copias_no_referencias(emergencias):
    emergencias.guardar(emg())
    emergencias.obtener("EMG-0001").cancelar()
    assert emergencias.obtener("EMG-0001").estado.nombre is E.RECIBIDA


def test_siguiente_id_es_secuencial_y_no_se_repite(emergencias):
    ids = [emergencias.siguiente_id() for _ in range(3)]
    assert ids == ["EMG-0001", "EMG-0002", "EMG-0003"]


# --- Hospitales ---------------------------------------------------------------

def hosp(id="HOS-1", **kw):
    datos = dict(
        nombre="Clínica Prueba", ubicacion=Ubicacion(4.83, -75.68),
        especialidades=frozenset({Especialidad.GENERAL, Especialidad.TRAUMA}),
        camas_disponibles=3, camas_uci_disponibles=1,
    )
    datos.update(kw)
    return Hospital(id, **datos)


def test_hospital_ida_y_vuelta_conserva_todos_los_campos(hospitales):
    hospitales.guardar(hosp(camas_disponibles=1, capacidad_camas=5, capacidad_uci=2))
    h = hospitales.obtener("HOS-1")
    assert h.nombre == "Clínica Prueba" and h.ubicacion == Ubicacion(4.83, -75.68)
    assert h.especialidades == frozenset({Especialidad.GENERAL, Especialidad.TRAUMA})
    assert (h.camas_disponibles, h.camas_uci_disponibles) == (1, 1)
    assert (h.capacidad_camas, h.capacidad_uci) == (5, 2)


def test_hospital_inexistente_lanza_recurso_no_encontrado(hospitales):
    with pytest.raises(RecursoNoEncontradoError):
        hospitales.obtener("HOS-999")


def test_hospital_listar_y_actualizar(hospitales):
    hospitales.guardar(hosp("A"))
    hospitales.guardar(hosp("B"))
    h = hospitales.obtener("A")
    h.reservar_cama(requiere_uci=False)
    hospitales.guardar(h)
    assert [x.id for x in hospitales.listar()] == ["A", "B"]
    assert hospitales.obtener("A").camas_disponibles == 2
    assert hospitales.obtener("B").camas_disponibles == 3


# --- Unidad de trabajo --------------------------------------------------------

def test_uow_confirma_y_es_reentrante(uow, ambulancias):
    with uow:
        with uow:
            ambulancias.guardar(amb("A"))
        ambulancias.guardar(amb("B"))
    assert [a.id for a in ambulancias.listar()] == ["A", "B"]


def test_uow_propaga_la_excepcion(uow):
    with pytest.raises(ValueError):
        with uow:
            raise ValueError("fallo")
