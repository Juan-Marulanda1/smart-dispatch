from tests.api.conftest import emergencia, llenar_flota, recorrer_hasta_liberar


def test_salud(cliente):
    respuesta = cliente.get("/salud")
    assert respuesta.status_code == 200 and respuesta.json() == {"estado": "ok"}


def test_flujo_completo_y_la_pendiente_se_asigna_sola(cliente):
    asignadas = llenar_flota(cliente)
    resp = cliente.post("/emergencias", json=emergencia(paciente="Pendiente"))
    assert resp.status_code == 202
    pendiente = resp.json()
    assert pendiente["estado"] == "EN_ESPERA" and pendiente["ambulancia_id"] is None

    cola = cliente.get("/emergencias/pendientes").json()
    assert [(p["emergencia_id"], p["posicion"]) for p in cola] == [(pendiente["id"], 1)]

    primera = asignadas[0]
    assert primera["estado"] == "ASIGNADA"
    recorrer_hasta_liberar(cliente, primera["ambulancia_id"])

    despues = cliente.get(f"/emergencias/{pendiente['id']}").json()
    assert despues["estado"] == "ASIGNADA"
    assert despues["ambulancia_id"] == primera["ambulancia_id"]
    assert cliente.get("/emergencias/pendientes").json() == []
    assert cliente.get(f"/emergencias/{primera['id']}").json()["estado"] == "CERRADA"


def test_registrar_rojo_asigna_ambulancia_y_hospital_con_uci(cliente):
    resp = cliente.post("/emergencias", json=emergencia("ROJO"))
    assert resp.status_code == 201
    cuerpo = resp.json()
    assert cuerpo["estado"] == "ASIGNADA" and cuerpo["requiere_uci"] is True
    assert cuerpo["hospital_destino_id"] == "HOS-02"
    assert cuerpo["origen_triaje"] == "MANUAL"


def test_registrar_con_signos_vitales_usa_triaje_automatico(cliente):
    signos = {"respira": True, "frecuencia_cardiaca": 90, "saturacion_o2": 80, "nivel_consciencia": "ALERTA"}
    resp = cliente.post("/emergencias", json={"paciente": "Ana", "latitud": 4.82, "longitud": -75.69,
                                              "signos_vitales": signos})
    cuerpo = resp.json()
    assert resp.status_code == 201
    assert cuerpo["gravedad"] == "ROJO" and cuerpo["origen_triaje"] == "AUTOMATICO"
    assert "SpO2" in cuerpo["motivo_triaje"]


def test_triaje_evaluar_no_registra_nada(cliente):
    signos = {"respira": False, "frecuencia_cardiaca": 0, "saturacion_o2": 0, "nivel_consciencia": "NO_RESPONDE"}
    resp = cliente.post("/triaje/evaluar", json=signos)
    assert resp.status_code == 200
    assert resp.json()["gravedad"] == "NEGRO" and resp.json()["regla_aplicada"] == "ReglaSinSignosVitales"
    assert cliente.get("/emergencias").json() == []


def test_listados_y_filtros_por_estado(cliente):
    llenar_flota(cliente)
    cliente.post("/emergencias", json=emergencia(paciente="espera"))
    assert len(cliente.get("/emergencias").json()) == 8
    assert len(cliente.get("/emergencias", params={"estado": "EN_ESPERA"}).json()) == 1
    assert len(cliente.get("/ambulancias").json()) == 7
    assert cliente.get("/ambulancias", params={"estado": "DISPONIBLE"}).json() == []
    assert len(cliente.get("/ambulancias", params={"estado": "EN_CAMINO"}).json()) == 7


def test_ambulancia_ciclo_y_mantenimiento(cliente):
    assert cliente.post("/ambulancias/AMB-01/mantenimiento").json()["estado"] == "EN_MANTENIMIENTO"
    assert cliente.get("/ambulancias/AMB-01").json()["estado"] == "EN_MANTENIMIENTO"
    assert cliente.post("/ambulancias/AMB-01/fin-mantenimiento").json()["estado"] == "DISPONIBLE"


def test_cancelar_una_pendiente(cliente):
    llenar_flota(cliente)
    pendiente = cliente.post("/emergencias", json=emergencia()).json()
    resp = cliente.post(f"/emergencias/{pendiente['id']}/cancelar")
    assert resp.status_code == 200 and resp.json()["estado"] == "CANCELADA"
    assert cliente.get("/emergencias/pendientes").json() == []


def test_hospitales_y_alta_de_paciente(cliente):
    hospitales = {h["id"]: h for h in cliente.get("/hospitales").json()}
    assert hospitales["HOS-02"]["camas_uci_disponibles"] == 3
    assert "CARDIOLOGIA" in hospitales["HOS-02"]["especialidades"]

    cliente.post("/emergencias", json=emergencia("ROJO"))  # reserva una UCI en HOS-02
    assert cliente.get("/hospitales").json()[1]["camas_uci_disponibles"] == 2
    alta = cliente.post("/hospitales/HOS-02/alta-paciente", json={"requiere_uci": True})
    assert alta.status_code == 200 and alta.json()["camas_uci_disponibles"] == 3


def test_reasignar_hospital_cuando_no_habia_capacidad(cliente):
    rojas = [cliente.post("/emergencias", json=emergencia("ROJO", paciente=f"R{i}")).json()
             for i in range(7)]
    sin_destino = next(r for r in rojas if r["hospital_destino_id"] is None)
    assert sin_destino["estado"] == "ASIGNADA"  # se despachó igual

    cliente.post("/hospitales/HOS-02/alta-paciente", json={"requiere_uci": True})
    resp = cliente.post(f"/emergencias/{sin_destino['id']}/reasignar-hospital")

    assert resp.status_code == 200 and resp.json()["hospital_id"] == "HOS-02"
    assert cliente.get(f"/emergencias/{sin_destino['id']}").json()["hospital_destino_id"] == "HOS-02"
