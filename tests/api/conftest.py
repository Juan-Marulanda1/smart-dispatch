import pytest
from fastapi.testclient import TestClient

from adapters.entrada.api.app import crear_app
from bootstrap import construir_sistema
from tests.dobles import RelojFijo


@pytest.fixture(params=["memoria", "sqlite"])
def cliente(request, tmp_path) -> TestClient:
    """API sobre un sistema de prueba (flota y hospitales semilla), con cada persistencia:
    la misma API pasa los mismos tests con memoria y con SQLite."""
    sistema = construir_sistema(
        request.param, reloj=RelojFijo(), ruta_db=str(tmp_path / "api.db")
    )
    return TestClient(crear_app(sistema))


def emergencia(gravedad="AMARILLO", paciente="Paciente", **extra) -> dict:
    return {"paciente": paciente, "latitud": 4.82, "longitud": -75.69, "gravedad": gravedad, **extra}


def llenar_flota(cliente: TestClient) -> list[dict]:
    """7 emergencias AMARILLAS: ocupan las 7 ambulancias semilla."""
    return [cliente.post("/emergencias", json=emergencia(paciente=f"P{i}")).json() for i in range(7)]


def recorrer_hasta_liberar(cliente: TestClient, ambulancia_id: str) -> None:
    for ruta in ("llegada-escena", "traslado", "llegada-hospital", "liberar"):
        assert cliente.post(f"/ambulancias/{ambulancia_id}/{ruta}").status_code == 200
