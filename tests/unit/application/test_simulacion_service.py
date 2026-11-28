import pytest

from adapters.salida.reloj_simulado import RelojSimuladoAdapter
from application.puertos.entrada import RegistrarEmergenciaComando
from application.simulacion_service import SimulacionService
from domain.estados.estados_ambulancia import EstadoAmbulanciaNombre as E
from domain.value_objects import Gravedad


@pytest.fixture
def reloj_sim() -> RelojSimuladoAdapter:
    return RelojSimuladoAdapter()


@pytest.fixture
def simulacion(repo_ambulancias, repo_emergencias, repo_hospitales, uow, ciclo, reloj_sim):
    return SimulacionService(
        repo_ambulancias, repo_emergencias, repo_hospitales, uow, ciclo, reloj_sim
    )


def test_ambulancia_completa_el_ciclo_sola(despacho, simulacion, repo_ambulancias, repo_emergencias):
    resultado = despacho.ejecutar(
        RegistrarEmergenciaComando("Ana", 4.82, -75.69, Gravedad.ROJO)
    )
    ambulancia = repo_ambulancias.obtener(resultado.ambulancia_id)
    inicio = ambulancia.ubicacion
    estados = [ambulancia.estado.nombre]

    for _ in range(200):
        simulacion.avanzar(30)
        estados.append(repo_ambulancias.obtener(ambulancia.id).estado.nombre)
        if estados[-1] is E.DISPONIBLE:
            break

    visitados = list(dict.fromkeys(estados))
    assert visitados == [E.EN_CAMINO, E.EN_ESCENA, E.TRASLADANDO, E.EN_HOSPITAL, E.DISPONIBLE]
    assert repo_ambulancias.obtener(ambulancia.id).ubicacion != inicio
    assert repo_emergencias.obtener(resultado.emergencia_id).estado.nombre.value == "CERRADA"


def test_la_ambulancia_se_mueve_gradualmente_hacia_la_escena(despacho, simulacion, repo_ambulancias):
    resultado = despacho.ejecutar(RegistrarEmergenciaComando("Ana", 4.82, -75.69, Gravedad.ROJO))
    ambulancia = repo_ambulancias.obtener(resultado.ambulancia_id)
    distancia_inicial = ambulancia.ubicacion.distancia_km(
        repo_ambulancias.obtener(ambulancia.id).ubicacion.__class__(4.82, -75.69)
    )
    simulacion.avanzar(5)
    despues = repo_ambulancias.obtener(ambulancia.id)
    assert despues.estado.nombre is E.EN_CAMINO
    assert despues.ubicacion.distancia_km(ambulancia.ubicacion.__class__(4.82, -75.69)) < distancia_inicial


def test_unidades_disponibles_no_se_mueven(simulacion, repo_ambulancias, reloj_sim):
    antes = {a.id: a.ubicacion for a in repo_ambulancias.listar()}
    hora = reloj_sim.ahora()
    estado = simulacion.avanzar(600)
    assert {a.id: a.ubicacion for a in repo_ambulancias.listar()} == antes
    assert estado.hora_simulada > hora
