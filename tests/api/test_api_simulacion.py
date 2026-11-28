import pytest
from fastapi.testclient import TestClient

from adapters.entrada.api.app import crear_app
from adapters.salida.reloj_simulado import RelojSimuladoAdapter
from bootstrap import construir_sistema
from tests.api.conftest import emergencia
from tests.dobles import RelojFijo


@pytest.fixture(params=["memoria", "sqlite"])
def cliente_sim(request, tmp_path) -> TestClient:
    sistema = construir_sistema(
        request.param, reloj=RelojSimuladoAdapter(), ruta_db=str(tmp_path / "sim.db")
    )
    return TestClient(crear_app(sistema))


def test_la_simulacion_lleva_el_caso_hasta_el_cierre(cliente_sim):
    asignada = cliente_sim.post("/emergencias", json=emergencia("ROJO")).json()
    ambulancia_id = asignada["ambulancia_id"]
    hora0 = cliente_sim.get("/simulacion").json()["hora_simulada"]

    estados = set()
    for _ in range(300):
        assert cliente_sim.post("/simulacion/avanzar", json={"segundos": 30}).status_code == 200
        estado = cliente_sim.get(f"/ambulancias/{ambulancia_id}").json()["estado"]
        estados.add(estado)
        if estado == "DISPONIBLE":
            break

    assert {"EN_CAMINO", "EN_ESCENA", "TRASLADANDO", "EN_HOSPITAL", "DISPONIBLE"} <= estados
    assert cliente_sim.get("/simulacion").json()["hora_simulada"] > hora0
    assert cliente_sim.get(f"/emergencias/{asignada['id']}").json()["estado"] == "CERRADA"


def test_segundos_deben_ser_positivos(cliente_sim):
    assert cliente_sim.post("/simulacion/avanzar", json={"segundos": 0}).status_code == 422


def test_sin_reloj_simulado_responde_409(tmp_path):
    sistema = construir_sistema("memoria", reloj=RelojFijo(), ruta_db=str(tmp_path / "x.db"))
    cliente = TestClient(crear_app(sistema))
    assert cliente.get("/simulacion").status_code == 409
