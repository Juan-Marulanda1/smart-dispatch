"""Registros de estrategias: resuelven por gravedad sin if/elif y fallan con un
error de dominio (no con KeyError) cuando falta el cableado en bootstrap.py."""
import pytest

from application.registros import RegistroEstrategiasDespacho, RegistroEstrategiasHospital
from domain.errores import ErrorDominio, TriajeNoSoportadoError
from domain.estrategias.despacho import EstrategiaCodigoAmarillo, EstrategiaCodigoRojo
from domain.estrategias.seleccion_hospital import (
    HospitalMasCercanoConCama,
    HospitalMasCercanoConUCI,
    SinHospitalDestino,
)
from domain.value_objects import Gravedad


def test_registro_hospital_devuelve_la_estrategia_de_cada_gravedad():
    registro = RegistroEstrategiasHospital()
    uci, cama, nulo = HospitalMasCercanoConUCI(), HospitalMasCercanoConCama(), SinHospitalDestino()
    registro.registrar(Gravedad.ROJO, uci)
    registro.registrar(Gravedad.AMARILLO, cama)
    registro.registrar(Gravedad.NEGRO, nulo)

    assert registro.obtener(Gravedad.ROJO) is uci
    assert registro.obtener(Gravedad.AMARILLO) is cama
    assert registro.obtener(Gravedad.NEGRO) is nulo


@pytest.mark.parametrize("gravedad", list(Gravedad))
def test_registro_hospital_vacio_lanza_error_de_dominio(gravedad):
    with pytest.raises(TriajeNoSoportadoError, match=gravedad.name):
        RegistroEstrategiasHospital().obtener(gravedad)


def test_registro_hospital_sin_la_gravedad_pedida_no_usa_otra():
    registro = RegistroEstrategiasHospital()
    registro.registrar(Gravedad.ROJO, HospitalMasCercanoConUCI())
    with pytest.raises(TriajeNoSoportadoError):
        registro.obtener(Gravedad.VERDE)


def test_registrar_de_nuevo_reemplaza_la_estrategia():
    despacho = RegistroEstrategiasDespacho()
    despacho.registrar(Gravedad.ROJO, EstrategiaCodigoRojo())
    reemplazo = EstrategiaCodigoAmarillo()
    despacho.registrar(Gravedad.ROJO, reemplazo)
    assert despacho.obtener(Gravedad.ROJO) is reemplazo

    hospital = RegistroEstrategiasHospital()
    hospital.registrar(Gravedad.ROJO, HospitalMasCercanoConUCI())
    otra = HospitalMasCercanoConCama()
    hospital.registrar(Gravedad.ROJO, otra)
    assert hospital.obtener(Gravedad.ROJO) is otra


def test_los_errores_de_registro_no_filtran_keyerror():
    """El adaptador HTTP traduce ErrorDominio; un KeyError se volvería un 500."""
    for registro in (RegistroEstrategiasDespacho(), RegistroEstrategiasHospital()):
        with pytest.raises(ErrorDominio) as info:
            registro.obtener(Gravedad.ROJO)
        assert not isinstance(info.value, KeyError)
        assert info.value.__suppress_context__
