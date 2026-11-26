from domain.entidades.ambulancia import Ambulancia
from domain.estrategias.despacho import EstrategiaCodigoAmarillo, EstrategiaCodigoRojo
from domain.value_objects import Gravedad, TipoAmbulancia, Ubicacion
from tests.dobles import CENTRO, hacer_emergencia

CERCA = Ubicacion(4.8140, -75.6960)
LEJOS = Ubicacion(4.9000, -75.6000)


def amb(id, tipo, ubicacion):
    return Ambulancia(id, tipo, ubicacion)


def test_rojo_prefiere_medicalizada_aunque_basica_este_mas_cerca():
    flota = [amb("B", TipoAmbulancia.BASICA, CERCA), amb("M", TipoAmbulancia.MEDICALIZADA, LEJOS)]
    elegida = EstrategiaCodigoRojo().seleccionar_unidad(hacer_emergencia(Gravedad.ROJO), flota)
    assert elegida.id == "M"


def test_amarillo_prefiere_basica_aunque_medicalizada_este_mas_cerca():
    flota = [amb("B", TipoAmbulancia.BASICA, LEJOS), amb("M", TipoAmbulancia.MEDICALIZADA, CERCA)]
    elegida = EstrategiaCodigoAmarillo().seleccionar_unidad(hacer_emergencia(Gravedad.AMARILLO), flota)
    assert elegida.id == "B"


def test_rojo_usa_respaldo_si_no_hay_medicalizada():
    flota = [amb("B", TipoAmbulancia.BASICA, CERCA)]
    assert EstrategiaCodigoRojo().seleccionar_unidad(hacer_emergencia(), flota).id == "B"


def test_amarillo_usa_respaldo_si_no_hay_basica():
    flota = [amb("M", TipoAmbulancia.MEDICALIZADA, CERCA)]
    assert EstrategiaCodigoAmarillo().seleccionar_unidad(hacer_emergencia(Gravedad.AMARILLO), flota).id == "M"


def test_sin_disponibles_devuelve_none():
    assert EstrategiaCodigoRojo().seleccionar_unidad(hacer_emergencia(), []) is None
    assert EstrategiaCodigoAmarillo().seleccionar_unidad(hacer_emergencia(Gravedad.AMARILLO), []) is None


def test_elige_la_mas_cercana_del_tipo_preferido():
    flota = [
        amb("LEJOS", TipoAmbulancia.MEDICALIZADA, LEJOS),
        amb("CERCA", TipoAmbulancia.MEDICALIZADA, CERCA),
    ]
    assert EstrategiaCodigoRojo().seleccionar_unidad(hacer_emergencia(ubicacion=CENTRO), flota).id == "CERCA"
