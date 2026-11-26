import pytest

from application.puertos.entrada import RegistrarEmergenciaComando
from domain.errores import TransicionInvalidaError
from domain.estados.estados_ambulancia import EstadoAmbulanciaNombre as A
from domain.estados.estados_emergencia import EstadoEmergenciaNombre as E
from domain.eventos import EmergenciaCancelada, EmergenciaCerrada, EstadoAmbulanciaCambiado
from domain.value_objects import Gravedad


@pytest.fixture
def asignada(despacho):
    return despacho.ejecutar(RegistrarEmergenciaComando("Carlos", 4.82, -75.69, Gravedad.ROJO))


def _estados_emitidos(espia):
    return [
        (e.estado_anterior, e.estado_nuevo)
        for e in espia.eventos
        if isinstance(e, EstadoAmbulanciaCambiado)
    ]


def test_recorrido_completo_de_punta_a_punta(
    ciclo, asignada, espia, repo_ambulancias, repo_emergencias
):
    amb_id, emg_id = asignada.ambulancia_id, asignada.emergencia_id
    assert asignada.estado == E.ASIGNADA.value

    ciclo.registrar_llegada_a_escena(amb_id)
    ciclo.iniciar_traslado(amb_id)
    ciclo.registrar_llegada_a_hospital(amb_id)
    assert repo_emergencias.obtener(emg_id).estado.nombre is E.ATENDIDA

    ciclo.liberar(amb_id)

    emergencia = repo_emergencias.obtener(emg_id)
    assert emergencia.estado.nombre is E.CERRADA
    assert emergencia.cerrada_en is not None
    ambulancia = repo_ambulancias.obtener(amb_id)
    assert ambulancia.estado.nombre is A.DISPONIBLE
    assert ambulancia.emergencia_asignada_id is None
    assert _estados_emitidos(espia) == [
        (A.EN_CAMINO, A.EN_ESCENA),
        (A.EN_ESCENA, A.TRASLADANDO),
        (A.TRASLADANDO, A.EN_HOSPITAL),
        (A.EN_HOSPITAL, A.DISPONIBLE),
    ]
    assert any(isinstance(e, EmergenciaCerrada) for e in espia.eventos)


def test_liberar_en_escena_atiende_y_cierra(ciclo, asignada, repo_emergencias):
    ciclo.registrar_llegada_a_escena(asignada.ambulancia_id)
    ciclo.liberar(asignada.ambulancia_id)
    assert repo_emergencias.obtener(asignada.emergencia_id).estado.nombre is E.CERRADA


def test_transicion_invalida_no_persiste_ni_publica(ciclo, asignada, espia, repo_ambulancias):
    antes = len(espia.eventos)
    with pytest.raises(TransicionInvalidaError):
        ciclo.iniciar_traslado(asignada.ambulancia_id)  # aún EN_CAMINO
    assert len(espia.eventos) == antes
    assert repo_ambulancias.obtener(asignada.ambulancia_id).estado.nombre is A.EN_CAMINO


def test_mantenimiento_saca_y_devuelve_la_unidad(ciclo, repo_ambulancias):
    ciclo.enviar_a_mantenimiento("AMB-01")
    assert repo_ambulancias.obtener("AMB-01").estado.nombre is A.EN_MANTENIMIENTO
    assert "AMB-01" not in [a.id for a in repo_ambulancias.listar_disponibles()]
    ciclo.finalizar_mantenimiento("AMB-01")
    assert repo_ambulancias.obtener("AMB-01").esta_disponible()


def test_no_se_puede_mantener_una_unidad_ocupada(ciclo, asignada):
    with pytest.raises(TransicionInvalidaError):
        ciclo.enviar_a_mantenimiento(asignada.ambulancia_id)


def test_cancelar_emergencia_recibida(despacho, espia, repo_emergencias):
    for _ in range(3):
        despacho.ejecutar(RegistrarEmergenciaComando("X", 4.8, -75.7, Gravedad.ROJO))
    sin_unidad = despacho.ejecutar(RegistrarEmergenciaComando("Y", 4.8, -75.7, Gravedad.ROJO))
    despacho.cancelar_emergencia(sin_unidad.emergencia_id)
    assert repo_emergencias.obtener(sin_unidad.emergencia_id).estado.nombre is E.CANCELADA
    assert isinstance(espia.eventos[-1], EmergenciaCancelada)


def test_cancelar_emergencia_asignada_es_invalido(despacho, asignada):
    with pytest.raises(TransicionInvalidaError):
        despacho.cancelar_emergencia(asignada.emergencia_id)
