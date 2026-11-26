from datetime import timedelta

from application.ciclo_ambulancia_service import CicloAmbulanciaService
from application.despacho_service import DespachoService
from application.puertos.entrada import RegistrarEmergenciaComando
from application.registros import RegistroEstrategiasDespacho
from domain.estados.estados_emergencia import EstadoEmergenciaNombre as E
from domain.estrategias.despacho import EstrategiaCodigoAmarillo
from domain.eventos import EmergenciaAsignadaDesdeCola, EmergenciaEnEspera
from domain.value_objects import Gravedad
from tests.dobles import EstrategiaSoloMedicalizada


def cmd(gravedad, paciente="P"):
    return RegistrarEmergenciaComando(paciente, 4.82, -75.69, gravedad)


def ocupar_flota(despacho):
    """3 emergencias AMARILLAS: toman AMB-01 (básica) y luego las dos medicalizadas."""
    for _ in range(3):
        despacho.ejecutar(cmd(Gravedad.AMARILLO, "ocupante"))


def liberar(ciclo, ambulancia_id):
    ciclo.registrar_llegada_a_escena(ambulancia_id)
    ciclo.liberar(ambulancia_id)


def desde_cola(espia):
    return [e for e in espia.eventos if isinstance(e, EmergenciaAsignadaDesdeCola)]


def test_sin_unidades_queda_en_espera_y_publica_posicion(despacho, espia, repo_emergencias):
    ocupar_flota(despacho)
    resultado = despacho.ejecutar(cmd(Gravedad.ROJO))

    assert resultado.estado == E.EN_ESPERA.value
    assert resultado.ambulancia_id is None
    evento = next(e for e in espia.eventos if isinstance(e, EmergenciaEnEspera))
    assert evento.posicion_en_cola == 1
    assert [e.id for e in repo_emergencias.listar_en_espera()] == [resultado.emergencia_id]


def test_la_posicion_refleja_la_prioridad(despacho, espia):
    ocupar_flota(despacho)
    despacho.ejecutar(cmd(Gravedad.AMARILLO))
    despacho.ejecutar(cmd(Gravedad.ROJO))
    posiciones = [e.posicion_en_cola for e in espia.eventos if isinstance(e, EmergenciaEnEspera)]
    assert posiciones == [1, 1]  # el rojo se coloca por delante del amarillo


def test_liberar_asigna_la_pendiente_mas_urgente(despacho, ciclo, repo_emergencias):
    ocupar_flota(despacho)
    amarilla = despacho.ejecutar(cmd(Gravedad.AMARILLO, "amarilla"))
    roja = despacho.ejecutar(cmd(Gravedad.ROJO, "roja"))

    liberar(ciclo, "AMB-01")

    assert repo_emergencias.obtener(roja.emergencia_id).estado.nombre is E.ASIGNADA
    assert repo_emergencias.obtener(amarilla.emergencia_id).estado.nombre is E.EN_ESPERA


def test_pendiente_incompatible_no_bloquea_a_las_siguientes(
    repo_ambulancias, repo_emergencias, repo_hospitales, asignador, uow, triaje, politica, bus, reloj
):
    registro = RegistroEstrategiasDespacho()
    registro.registrar(Gravedad.ROJO, EstrategiaSoloMedicalizada())  # más urgente pero exigente
    registro.registrar(Gravedad.AMARILLO, EstrategiaCodigoAmarillo())
    despacho = DespachoService(
        repo_ambulancias, repo_emergencias, registro, asignador, uow, triaje, politica, bus, reloj
    )
    ciclo = CicloAmbulanciaService(
        repo_ambulancias, repo_emergencias, repo_hospitales, uow, despacho, bus, reloj
    )
    ocupar_flota(despacho)
    exigente = despacho.ejecutar(cmd(Gravedad.ROJO, "exigente"))
    comun = despacho.ejecutar(cmd(Gravedad.AMARILLO, "comun"))

    liberar(ciclo, "AMB-01")  # solo queda libre una BASICA

    assert repo_emergencias.obtener(exigente.emergencia_id).estado.nombre is E.EN_ESPERA
    assert repo_emergencias.obtener(comun.emergencia_id).estado.nombre is E.ASIGNADA


def test_varias_liberaciones_vacian_la_cola_en_orden(despacho, ciclo, reloj, espia):
    ocupar_flota(despacho)
    ids = {}
    for nombre, gravedad in (
        ("amarilla", Gravedad.AMARILLO),
        ("roja_vieja", Gravedad.ROJO),
        ("roja_nueva", Gravedad.ROJO),
    ):
        reloj.instante += timedelta(minutes=1)
        ids[nombre] = despacho.ejecutar(cmd(gravedad, nombre)).emergencia_id

    for _ in range(3):
        liberar(ciclo, "AMB-01")

    asignadas = [e.emergencia_id for e in desde_cola(espia)]
    assert asignadas == [ids["roja_vieja"], ids["roja_nueva"], ids["amarilla"]]


def test_cancelada_sale_de_la_cola(despacho, repo_emergencias):
    ocupar_flota(despacho)
    pendiente = despacho.ejecutar(cmd(Gravedad.ROJO))
    despacho.cancelar_emergencia(pendiente.emergencia_id)
    assert repo_emergencias.listar_en_espera() == []


def test_finalizar_mantenimiento_tambien_procesa_la_cola(despacho, ciclo, repo_emergencias):
    ciclo.enviar_a_mantenimiento("AMB-01")
    despacho.ejecutar(cmd(Gravedad.ROJO))
    despacho.ejecutar(cmd(Gravedad.ROJO))
    pendiente = despacho.ejecutar(cmd(Gravedad.ROJO))
    assert pendiente.estado == E.EN_ESPERA.value

    ciclo.finalizar_mantenimiento("AMB-01")

    assert repo_emergencias.obtener(pendiente.emergencia_id).estado.nombre is E.ASIGNADA


def test_procesar_cola_sin_pendientes_o_sin_unidades_no_hace_nada(despacho):
    assert despacho.procesar_cola() == []
    ocupar_flota(despacho)
    despacho.ejecutar(cmd(Gravedad.ROJO))
    assert despacho.procesar_cola() == []


def test_listar_pendientes_con_posicion_y_minutos(despacho, consultas, reloj):
    ocupar_flota(despacho)
    despacho.ejecutar(cmd(Gravedad.AMARILLO, "amarilla"))
    reloj.instante += timedelta(minutes=5)
    despacho.ejecutar(cmd(Gravedad.ROJO, "roja"))
    reloj.instante += timedelta(minutes=10)

    pendientes = consultas.ejecutar()

    assert [(p.paciente, p.posicion, p.minutos_espera) for p in pendientes] == [
        ("roja", 1, 10),
        ("amarilla", 2, 15),
    ]
