import pytest

from application.puertos.entrada import RegistrarEmergenciaComando
from domain.errores import TransicionInvalidaError
from domain.estados.estados_emergencia import EstadoEmergenciaNombre as E
from domain.estrategias.despacho import EstrategiaCodigoNegro
from domain.eventos import HospitalAsignado, SinCapacidadHospitalaria
from domain.value_objects import Especialidad, Gravedad, SignosVitales, NivelConsciencia


def cmd(gravedad=Gravedad.AMARILLO, especialidad=Especialidad.GENERAL):
    return RegistrarEmergenciaComando("Paciente", 4.82, -75.69, gravedad, especialidad=especialidad)


def eventos(espia, tipo):
    return [e for e in espia.eventos if isinstance(e, tipo)]


def camas(repo, id):
    h = repo.obtener(id)
    return h.camas_disponibles, h.camas_uci_disponibles


def test_rojo_reserva_uci_aunque_el_mas_cercano_no_tenga(
    despacho, espia, repo_emergencias, repo_hospitales
):
    r = despacho.ejecutar(cmd(Gravedad.ROJO))

    assert repo_emergencias.obtener(r.emergencia_id).hospital_destino_id == "H-CENTRAL"
    assert camas(repo_hospitales, "H-CENTRAL") == (2, 0)
    assert camas(repo_hospitales, "H-NORTE") == (2, 0)  # el más cercano ni se toca
    [evento] = eventos(espia, HospitalAsignado)
    assert (evento.hospital_id, evento.requiere_uci) == ("H-CENTRAL", True)


def test_amarillo_reserva_cama_general_en_el_mas_cercano(despacho, repo_hospitales):
    despacho.ejecutar(cmd(Gravedad.AMARILLO))
    assert camas(repo_hospitales, "H-NORTE") == (1, 0)


def test_especialidad_pediatrica_va_al_hospital_pediatrico(despacho, repo_emergencias):
    r = despacho.ejecutar(cmd(Gravedad.AMARILLO, Especialidad.PEDIATRIA))
    assert repo_emergencias.obtener(r.emergencia_id).hospital_destino_id == "H-PEDIATRICO"


def test_respaldo_cuando_la_especialidad_no_tiene_cama(despacho, repo_emergencias):
    despacho.ejecutar(cmd(Gravedad.AMARILLO, Especialidad.PEDIATRIA))  # llena su única cama
    r = despacho.ejecutar(cmd(Gravedad.AMARILLO, Especialidad.PEDIATRIA))
    assert repo_emergencias.obtener(r.emergencia_id).hospital_destino_id == "H-NORTE"


def test_negro_se_despacha_sin_hospital_y_sin_alerta(
    despacho, registro, espia, repo_emergencias, repo_hospitales
):
    registro.registrar(Gravedad.NEGRO, EstrategiaCodigoNegro())
    paro = SignosVitales(False, 0, 0, NivelConsciencia.NO_RESPONDE)
    # NEGRO solo usa BASICA: AMB-01 es la única
    r = despacho.ejecutar(
        RegistrarEmergenciaComando("Paro", 4.82, -75.69, signos_vitales=paro)
    )
    assert r.ambulancia_id == "AMB-01"
    assert repo_emergencias.obtener(r.emergencia_id).hospital_destino_id is None
    assert eventos(espia, HospitalAsignado) == []
    assert eventos(espia, SinCapacidadHospitalaria) == []
    assert camas(repo_hospitales, "H-CENTRAL") == (2, 1)


def _dos_rojos_y_uno_sin_uci(despacho):
    despacho.ejecutar(cmd(Gravedad.ROJO))
    despacho.ejecutar(cmd(Gravedad.ROJO))
    return despacho.ejecutar(cmd(Gravedad.ROJO))  # ya no queda UCI


def test_sin_capacidad_despacha_igual_y_publica_alerta(despacho, espia, repo_emergencias):
    r = _dos_rojos_y_uno_sin_uci(despacho)

    assert r.estado == E.ASIGNADA.value and r.ambulancia_id is not None
    assert repo_emergencias.obtener(r.emergencia_id).hospital_destino_id is None
    [alerta] = eventos(espia, SinCapacidadHospitalaria)
    assert alerta.emergencia_id == r.emergencia_id and alerta.requiere_uci is True


def test_reasignar_hospital_resuelve_el_destino_pendiente(
    despacho, hospitales, espia, repo_emergencias, repo_hospitales
):
    r = _dos_rojos_y_uno_sin_uci(despacho)
    hospitales.liberar_cama("H-CENTRAL", requiere_uci=True)  # alta de un paciente UCI

    resultado = hospitales.reasignar_hospital(r.emergencia_id)

    assert resultado.hospital_id == "H-CENTRAL"
    assert repo_emergencias.obtener(r.emergencia_id).hospital_destino_id == "H-CENTRAL"
    assert camas(repo_hospitales, "H-CENTRAL") == (2, 0)
    assert eventos(espia, HospitalAsignado)[-1].emergencia_id == r.emergencia_id


def test_reasignar_sin_capacidad_devuelve_none_y_vuelve_a_alertar(despacho, hospitales, espia):
    r = _dos_rojos_y_uno_sin_uci(despacho)
    resultado = hospitales.reasignar_hospital(r.emergencia_id)
    assert resultado.hospital_id is None
    assert len(eventos(espia, SinCapacidadHospitalaria)) == 2


def test_reasignar_con_destino_ya_asignado_es_invalido_y_no_consume_cama(
    despacho, hospitales, repo_hospitales
):
    r = despacho.ejecutar(cmd(Gravedad.ROJO))
    antes = camas(repo_hospitales, "H-CENTRAL")
    with pytest.raises(TransicionInvalidaError, match="ya tiene hospital"):
        hospitales.reasignar_hospital(r.emergencia_id)
    assert camas(repo_hospitales, "H-CENTRAL") == antes


def test_reasignar_emergencia_en_espera_es_invalido(despacho, hospitales):
    for _ in range(3):
        despacho.ejecutar(cmd(Gravedad.AMARILLO))
    en_espera = despacho.ejecutar(cmd(Gravedad.AMARILLO))
    assert en_espera.estado == E.EN_ESPERA.value
    with pytest.raises(TransicionInvalidaError):
        hospitales.reasignar_hospital(en_espera.emergencia_id)


def test_alta_no_puede_superar_la_capacidad(hospitales):
    with pytest.raises(TransicionInvalidaError):
        hospitales.liberar_cama("H-NORTE")  # nada ocupado


def test_liberar_desde_escena_devuelve_la_cama(despacho, ciclo, repo_hospitales):
    r = despacho.ejecutar(cmd(Gravedad.AMARILLO))
    assert camas(repo_hospitales, "H-NORTE") == (1, 0)
    ciclo.registrar_llegada_a_escena(r.ambulancia_id)
    ciclo.liberar(r.ambulancia_id)  # atendido en sitio
    assert camas(repo_hospitales, "H-NORTE") == (2, 0)


def test_liberar_desde_hospital_conserva_la_cama_hasta_el_alta(despacho, ciclo, hospitales, repo_hospitales):
    r = despacho.ejecutar(cmd(Gravedad.AMARILLO))
    for paso in (ciclo.registrar_llegada_a_escena, ciclo.iniciar_traslado,
                 ciclo.registrar_llegada_a_hospital, ciclo.liberar):
        paso(r.ambulancia_id)
    assert camas(repo_hospitales, "H-NORTE") == (1, 0)  # el paciente sigue internado
    hospitales.liberar_cama("H-NORTE")
    assert camas(repo_hospitales, "H-NORTE") == (2, 0)


def test_llegada_a_hospital_mueve_la_ambulancia(despacho, ciclo, repo_ambulancias, repo_hospitales):
    r = despacho.ejecutar(cmd(Gravedad.AMARILLO))
    for paso in (ciclo.registrar_llegada_a_escena, ciclo.iniciar_traslado,
                 ciclo.registrar_llegada_a_hospital):
        paso(r.ambulancia_id)
    assert repo_ambulancias.obtener(r.ambulancia_id).ubicacion == repo_hospitales.obtener("H-NORTE").ubicacion


def test_asignacion_desde_la_cola_tambien_reserva_hospital(
    despacho, ciclo, repo_emergencias, repo_hospitales
):
    for _ in range(3):
        despacho.ejecutar(cmd(Gravedad.AMARILLO))
    pendiente = despacho.ejecutar(cmd(Gravedad.ROJO))
    assert pendiente.estado == E.EN_ESPERA.value

    ciclo.registrar_llegada_a_escena("AMB-01")
    ciclo.liberar("AMB-01")

    emergencia = repo_emergencias.obtener(pendiente.emergencia_id)
    assert emergencia.estado.nombre is E.ASIGNADA
    assert emergencia.hospital_destino_id == "H-CENTRAL"
    assert camas(repo_hospitales, "H-CENTRAL")[1] == 0


def test_listar_hospitales(consultas):
    dtos = {h.id: h for h in consultas.listar_hospitales()}
    assert set(dtos) == {"H-NORTE", "H-CENTRAL", "H-PEDIATRICO"}
    assert dtos["H-CENTRAL"].camas_uci_disponibles == 1
    assert Especialidad.CARDIOLOGIA in dtos["H-CENTRAL"].especialidades
