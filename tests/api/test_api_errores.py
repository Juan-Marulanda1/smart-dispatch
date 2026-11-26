import pytest

from tests.api.conftest import emergencia


def assert_error(respuesta, codigo, tipo):
    assert respuesta.status_code == codigo
    cuerpo = respuesta.json()
    assert set(cuerpo) == {"error", "detalle"}
    assert cuerpo["error"] == tipo and cuerpo["detalle"]


@pytest.mark.parametrize(
    "metodo,ruta",
    [
        ("get", "/emergencias/EMG-9999"),
        ("post", "/emergencias/EMG-9999/cancelar"),
        ("post", "/emergencias/EMG-9999/reasignar-hospital"),
        ("get", "/ambulancias/AMB-999"),
        ("post", "/ambulancias/AMB-999/liberar"),
        ("post", "/ambulancias/AMB-999/llegada-escena"),
        ("post", "/hospitales/HOS-999/alta-paciente"),
    ],
)
def test_404_recurso_no_encontrado(cliente, metodo, ruta):
    assert_error(getattr(cliente, metodo)(ruta), 404, "RecursoNoEncontradoError")


def test_409_liberar_una_ambulancia_disponible(cliente):
    respuesta = cliente.post("/ambulancias/AMB-01/liberar")
    assert_error(respuesta, 409, "TransicionInvalidaError")
    assert "AMB-01 está DISPONIBLE" in respuesta.json()["detalle"]


@pytest.mark.parametrize("ruta", ["traslado", "llegada-hospital", "fin-mantenimiento"])
def test_409_transiciones_fuera_de_orden(cliente, ruta):
    assert_error(cliente.post(f"/ambulancias/AMB-01/{ruta}"), 409, "TransicionInvalidaError")


def test_409_cancelar_una_emergencia_ya_asignada(cliente):
    asignada = cliente.post("/emergencias", json=emergencia()).json()
    assert_error(cliente.post(f"/emergencias/{asignada['id']}/cancelar"), 409, "TransicionInvalidaError")


def test_409_reasignar_hospital_con_destino_ya_asignado(cliente):
    roja = cliente.post("/emergencias", json=emergencia("ROJO")).json()
    respuesta = cliente.post(f"/emergencias/{roja['id']}/reasignar-hospital")
    assert_error(respuesta, 409, "TransicionInvalidaError")


def test_409_alta_sin_camas_ocupadas(cliente):
    assert_error(cliente.post("/hospitales/HOS-01/alta-paciente"), 409, "TransicionInvalidaError")


def test_422_sin_gravedad_ni_signos(cliente):
    cuerpo = {"paciente": "Ana", "latitud": 4.82, "longitud": -75.69}
    assert_error(cliente.post("/emergencias", json=cuerpo), 422, "DatosInvalidosError")


@pytest.mark.parametrize(
    "cambio",
    [
        {"latitud": 200},
        {"longitud": -500},
        {"paciente": ""},
        {"gravedad": "AZUL"},
        {"especialidad": "BRUJERIA"},
    ],
)
def test_422_validacion_de_la_peticion(cliente, cambio):
    assert_error(cliente.post("/emergencias", json=emergencia(**cambio)), 422, "ValidacionError")


def test_422_signos_vitales_fuera_de_rango(cliente):
    signos = {"respira": True, "frecuencia_cardiaca": 999, "saturacion_o2": 98, "nivel_consciencia": "ALERTA"}
    assert_error(cliente.post("/triaje/evaluar", json=signos), 422, "ValidacionError")


def test_422_filtro_de_estado_desconocido(cliente):
    assert_error(cliente.get("/emergencias", params={"estado": "VOLANDO"}), 422, "ValidacionError")


def test_swagger_y_openapi_disponibles(cliente):
    assert cliente.get("/docs").status_code == 200
    esquema = cliente.get("/openapi.json").json()
    assert "/emergencias" in esquema["paths"] and "/ambulancias/{ambulancia_id}/liberar" in esquema["paths"]
