"""CORS (Fase 9): el frontend React corre en otro origen (Vite, puerto 5173) y solo
puede llamar a la API si su origen está permitido."""
from fastapi.testclient import TestClient

from adapters.entrada.api.app import crear_app, origenes_permitidos
from bootstrap import construir_sistema
from tests.dobles import RelojFijo

FRONTEND = "http://localhost:5173"


def _cliente(origenes=None) -> TestClient:
    return TestClient(crear_app(construir_sistema(reloj=RelojFijo()), origenes))


def _preflight(cliente: TestClient, origen: str):
    return cliente.options(
        "/emergencias",
        headers={"Origin": origen, "Access-Control-Request-Method": "POST"},
    )


def test_el_origen_del_frontend_puede_llamar_a_la_api():
    respuesta = _preflight(_cliente(), FRONTEND)
    assert respuesta.status_code == 200
    assert respuesta.headers["access-control-allow-origin"] == FRONTEND


def test_un_origen_no_permitido_no_recibe_cabecera_cors():
    respuesta = _preflight(_cliente(), "http://sitio-malicioso.example")
    assert "access-control-allow-origin" not in respuesta.headers


def test_las_respuestas_normales_llevan_la_cabecera_para_el_frontend():
    respuesta = _cliente().get("/salud", headers={"Origin": FRONTEND})
    assert respuesta.headers["access-control-allow-origin"] == FRONTEND


def test_los_origenes_se_configuran_por_entorno(monkeypatch):
    monkeypatch.setenv("SMART_DISPATCH_CORS", "http://a.test, http://b.test,")
    assert origenes_permitidos() == ["http://a.test", "http://b.test"]


def test_por_defecto_se_permite_el_servidor_de_vite(monkeypatch):
    monkeypatch.delenv("SMART_DISPATCH_CORS", raising=False)
    assert FRONTEND in origenes_permitidos()


def test_se_pueden_inyectar_los_origenes():
    respuesta = _preflight(_cliente(["http://otro.test"]), FRONTEND)
    assert "access-control-allow-origin" not in respuesta.headers
