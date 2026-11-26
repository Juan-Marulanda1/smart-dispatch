import pytest

from application.bus_eventos import BusEventos
from application.despacho_service import DespachoService
from application.puertos.entrada import RegistrarEmergenciaComando
from application.registros import RegistroEstrategiasDespacho
from domain.errores import RecursoNoEncontradoError, TransicionInvalidaError, TriajeNoSoportadoError
from domain.eventos import AmbulanciaDespachada, AmbulanciaLiberada, EmergenciaEnEspera
from domain.estados.estados_emergencia import EstadoEmergenciaNombre
from domain.value_objects import Gravedad
from tests.dobles import ObservadorEspia, ObservadorQueFalla


def comando(gravedad=Gravedad.ROJO):
    return RegistrarEmergenciaComando("Carlos", 4.8200, -75.6900, gravedad)


def test_despacho_exitoso_publica_evento_y_persiste(despacho, espia, repo_ambulancias, repo_emergencias):
    resultado = despacho.ejecutar(comando())

    assert resultado.estado == EstadoEmergenciaNombre.ASIGNADA.value
    assert resultado.emergencia_id == "EMG-0001"
    assert resultado.ambulancia_id in {"AMB-02", "AMB-03"}  # ROJO → medicalizada
    [evento] = [e for e in espia.eventos if isinstance(e, AmbulanciaDespachada)]
    assert isinstance(evento, AmbulanciaDespachada)
    assert evento.ambulancia_id == resultado.ambulancia_id
    assert not repo_ambulancias.obtener(resultado.ambulancia_id).esta_disponible()
    assert repo_emergencias.obtener("EMG-0001").ambulancia_id == resultado.ambulancia_id


def test_gravedad_no_registrada_lanza_triaje_no_soportado(despacho):
    with pytest.raises(TriajeNoSoportadoError):
        despacho.ejecutar(comando(Gravedad.VERDE))


def test_sin_unidades_no_lanza_ni_pierde_la_emergencia(despacho, espia, repo_emergencias):
    for _ in range(3):
        despacho.ejecutar(comando())
    espia.eventos.clear()

    resultado = despacho.ejecutar(comando())

    assert resultado.estado == EstadoEmergenciaNombre.EN_ESPERA.value
    assert resultado.ambulancia_id is None
    assert any(isinstance(e, EmergenciaEnEspera) for e in espia.eventos)
    assert repo_emergencias.obtener(resultado.emergencia_id).ambulancia_id is None


def test_liberar_publica_evento(despacho, ciclo, espia):
    ambulancia_id = despacho.ejecutar(comando()).ambulancia_id
    ciclo.registrar_llegada_a_escena(ambulancia_id)
    ciclo.liberar(ambulancia_id)
    assert any(isinstance(e, AmbulanciaLiberada) for e in espia.eventos)


def test_liberar_inexistente_lanza_recurso_no_encontrado(ciclo):
    with pytest.raises(RecursoNoEncontradoError):
        ciclo.liberar("AMB-999")


def test_liberar_disponible_lanza_transicion_invalida(ciclo):
    with pytest.raises(TransicionInvalidaError):
        ciclo.liberar("AMB-01")


def test_observador_que_falla_no_rompe_el_despacho(
    repo_ambulancias, repo_emergencias, registro, asignador, uow, triaje, politica, reloj
):
    bus = BusEventos()
    espia = ObservadorEspia()
    bus.suscribir(ObservadorQueFalla())
    bus.suscribir(espia)
    servicio = DespachoService(
        repo_ambulancias, repo_emergencias, registro, asignador, uow, triaje, politica, bus, reloj
    )

    resultado = servicio.ejecutar(comando())

    assert resultado.estado == EstadoEmergenciaNombre.ASIGNADA.value
    assert any(isinstance(e, AmbulanciaDespachada) for e in espia.eventos)
    assert len(bus.errores_observadores) == len(espia.eventos)  # uno por evento


def test_registro_de_estrategias_vacio_lanza_error():
    with pytest.raises(TriajeNoSoportadoError):
        RegistroEstrategiasDespacho().obtener(Gravedad.ROJO)
