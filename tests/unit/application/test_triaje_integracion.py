import pytest

from application.despacho_service import DespachoService
from application.puertos.entrada import RegistrarEmergenciaComando
from application.registros import RegistroEstrategiasDespacho
from domain.errores import DatosInvalidosError
from domain.estados.estados_emergencia import EstadoEmergenciaNombre as E
from domain.estrategias.despacho import (
    EstrategiaCodigoAmarillo,
    EstrategiaCodigoNegro,
    EstrategiaCodigoRojo,
    EstrategiaCodigoVerde,
)
from domain.eventos import TriajeRealizado
from domain.value_objects import Gravedad, NivelConsciencia, OrigenTriaje, SignosVitales, TipoAmbulancia

CRITICO = SignosVitales(True, 80, 80, NivelConsciencia.ALERTA)  # SpO2 80 -> ROJO
SANO = SignosVitales(True, 80, 98, NivelConsciencia.ALERTA)  # -> VERDE


def cmd(gravedad=None, signos=None):
    return RegistrarEmergenciaComando("Paciente", 4.82, -75.69, gravedad, signos)


@pytest.fixture
def registro_completo() -> RegistroEstrategiasDespacho:
    registro = RegistroEstrategiasDespacho()
    registro.registrar(Gravedad.ROJO, EstrategiaCodigoRojo())
    registro.registrar(Gravedad.AMARILLO, EstrategiaCodigoAmarillo())
    registro.registrar(Gravedad.VERDE, EstrategiaCodigoVerde())
    registro.registrar(Gravedad.NEGRO, EstrategiaCodigoNegro())
    return registro


@pytest.fixture
def despacho_completo(
    repo_ambulancias, repo_emergencias, registro_completo, asignador, uow, triaje, politica, bus, reloj
) -> DespachoService:
    return DespachoService(
        repo_ambulancias, repo_emergencias, registro_completo, asignador, uow, triaje, politica, bus, reloj
    )


def test_triaje_automatico_guarda_signos_motivo_y_origen(despacho_completo, repo_emergencias):
    resultado = despacho_completo.ejecutar(cmd(signos=CRITICO))
    emergencia = repo_emergencias.obtener(resultado.emergencia_id)
    assert emergencia.gravedad is Gravedad.ROJO
    assert emergencia.origen_triaje is OrigenTriaje.AUTOMATICO
    assert emergencia.signos_vitales == CRITICO
    assert "SpO2" in emergencia.motivo_triaje


def test_triaje_manual_tiene_prioridad_sobre_los_signos(despacho_completo, repo_emergencias):
    resultado = despacho_completo.ejecutar(cmd(gravedad=Gravedad.AMARILLO, signos=CRITICO))
    emergencia = repo_emergencias.obtener(resultado.emergencia_id)
    assert emergencia.gravedad is Gravedad.AMARILLO
    assert emergencia.origen_triaje is OrigenTriaje.MANUAL
    assert emergencia.signos_vitales == CRITICO


def test_sin_gravedad_ni_signos_es_dato_invalido(despacho_completo, repo_emergencias):
    with pytest.raises(DatosInvalidosError):
        despacho_completo.ejecutar(cmd())
    assert repo_emergencias.listar() == []


def test_publica_triaje_realizado_con_regla_y_origen(despacho_completo, espia):
    despacho_completo.ejecutar(cmd(signos=CRITICO))
    [evento] = [e for e in espia.eventos if isinstance(e, TriajeRealizado)]
    assert evento.gravedad is Gravedad.ROJO
    assert evento.regla_aplicada == "ReglaSaturacionCritica"
    assert evento.origen is OrigenTriaje.AUTOMATICO


def test_evaluar_previsualiza_sin_registrar_ni_publicar(triaje, repo_emergencias, espia):
    resultado = triaje.ejecutar(CRITICO)
    assert resultado.gravedad is Gravedad.ROJO
    assert repo_emergencias.listar() == []
    assert espia.eventos == []


def test_verde_nunca_toma_una_medicalizada_aunque_sea_la_unica(
    despacho_completo, repo_ambulancias, repo_emergencias, ciclo
):
    ciclo.enviar_a_mantenimiento("AMB-01")  # la única BASICA sale de servicio
    resultado = despacho_completo.ejecutar(cmd(gravedad=Gravedad.VERDE))

    assert resultado.estado == E.EN_ESPERA.value
    medicalizadas = [a for a in repo_ambulancias.listar() if a.tipo is TipoAmbulancia.MEDICALIZADA]
    assert all(a.esta_disponible() for a in medicalizadas)


def test_negro_tampoco_consume_medicalizadas(despacho_completo, ciclo):
    ciclo.enviar_a_mantenimiento("AMB-01")
    resultado = despacho_completo.ejecutar(cmd(gravedad=Gravedad.NEGRO))
    assert resultado.estado == E.EN_ESPERA.value


def test_verde_usa_basica_si_hay(despacho_completo):
    resultado = despacho_completo.ejecutar(cmd(signos=SANO))
    assert resultado.ambulancia_id == "AMB-01"


def test_negro_queda_al_final_de_la_cola(despacho_completo, ciclo, consultas):
    ciclo.enviar_a_mantenimiento("AMB-01")
    despacho_completo.ejecutar(cmd(gravedad=Gravedad.NEGRO))
    despacho_completo.ejecutar(cmd(gravedad=Gravedad.VERDE))
    gravedades = [p.gravedad for p in consultas.ejecutar()]
    assert gravedades == [Gravedad.VERDE, Gravedad.NEGRO]
