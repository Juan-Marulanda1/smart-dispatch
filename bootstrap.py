"""Composition root: único lugar que conoce las clases concretas y arma todo por inyección."""
from collections.abc import Callable
from dataclasses import dataclass

from adapters.salida.notificacion.auditoria_log import AuditoriaLogAdapter
from adapters.salida.notificacion.hospital_notificador import HospitalNotificadorAdapter
from adapters.salida.persistencia.memoria.repositorio_ambulancias import (
    RepositorioAmbulanciasMemoria,
)
from adapters.salida.persistencia.memoria.repositorio_emergencias import (
    RepositorioEmergenciasMemoria,
)
from adapters.salida.reloj_sistema import RelojSistemaAdapter
from application.bus_eventos import BusEventos
from application.ciclo_ambulancia_service import CicloAmbulanciaService
from application.consultas_service import ConsultasService
from application.despacho_service import DespachoService
from application.puertos.entrada import (
    CancelarEmergenciaUseCase,
    CicloAmbulanciaUseCase,
    EvaluarTriajeUseCase,
    ListarPendientesUseCase,
    RegistrarEmergenciaUseCase,
)
from application.registros import RegistroEstrategiasDespacho
from application.triaje_service import TriajeService
from datos_iniciales import flota_inicial
from domain.errores import DatosInvalidosError
from domain.estrategias.despacho import (
    EstrategiaCodigoAmarillo,
    EstrategiaCodigoNegro,
    EstrategiaCodigoRojo,
    EstrategiaCodigoVerde,
)
from domain.politicas.prioridad_cola import PoliticaPrioridadCola
from domain.puertos.salida import (
    RelojPort,
    RepositorioAmbulanciasPort,
    RepositorioEmergenciasPort,
)
from domain.triaje.reglas import (
    ReglaFrecuenciaCardiacaAlterada,
    ReglaFrecuenciaCardiacaCritica,
    ReglaInconsciencia,
    ReglaNoDeambula,
    ReglaPorDefecto,
    ReglaSangradoActivo,
    ReglaSaturacionCritica,
    ReglaSinSignosVitales,
    ReglaTriaje,
)
from domain.value_objects import Gravedad


@dataclass
class Sistema:
    registrar_emergencia: RegistrarEmergenciaUseCase
    cancelar_emergencia: CancelarEmergenciaUseCase
    ciclo_ambulancia: CicloAmbulanciaUseCase
    listar_pendientes: ListarPendientesUseCase
    evaluar_triaje: EvaluarTriajeUseCase
    bus: BusEventos


def _repos_memoria() -> tuple[RepositorioAmbulanciasPort, RepositorioEmergenciasPort]:
    return RepositorioAmbulanciasMemoria(flota_inicial()), RepositorioEmergenciasMemoria()


_FABRICAS_PERSISTENCIA: dict[
    str, Callable[[], tuple[RepositorioAmbulanciasPort, RepositorioEmergenciasPort]]
] = {"memoria": _repos_memoria}  # la Fase 6 añade "sqlite"


def construir_cadena_triaje() -> ReglaTriaje:
    """Arma la cadena; el orden de esta lista ES el orden clínico de evaluación."""
    reglas = [
        ReglaSinSignosVitales,
        ReglaInconsciencia,
        ReglaSaturacionCritica,
        ReglaFrecuenciaCardiacaCritica,
        ReglaSangradoActivo,
        ReglaFrecuenciaCardiacaAlterada,
        ReglaNoDeambula,
        ReglaPorDefecto,
    ]
    cadena: ReglaTriaje | None = None
    for regla in reversed(reglas):
        cadena = regla(cadena)
    return cadena


def construir_sistema(persistencia: str = "memoria", reloj: RelojPort | None = None) -> Sistema:
    try:
        fabrica = _FABRICAS_PERSISTENCIA[persistencia]
    except KeyError:
        raise DatosInvalidosError(f"Persistencia no soportada: {persistencia}") from None
    ambulancias, emergencias = fabrica()
    reloj = reloj or RelojSistemaAdapter()

    estrategias = RegistroEstrategiasDespacho()
    estrategias.registrar(Gravedad.ROJO, EstrategiaCodigoRojo())
    estrategias.registrar(Gravedad.AMARILLO, EstrategiaCodigoAmarillo())
    estrategias.registrar(Gravedad.VERDE, EstrategiaCodigoVerde())
    estrategias.registrar(Gravedad.NEGRO, EstrategiaCodigoNegro())
    triaje = TriajeService(construir_cadena_triaje())

    bus = BusEventos()
    bus.suscribir(HospitalNotificadorAdapter())
    bus.suscribir(AuditoriaLogAdapter())

    politica_cola = PoliticaPrioridadCola()
    despacho = DespachoService(
        ambulancias, emergencias, estrategias, triaje, politica_cola, bus, reloj
    )
    return Sistema(
        registrar_emergencia=despacho,
        cancelar_emergencia=despacho,
        ciclo_ambulancia=CicloAmbulanciaService(ambulancias, emergencias, despacho, bus, reloj),
        listar_pendientes=ConsultasService(emergencias, politica_cola, reloj),
        evaluar_triaje=triaje,
        bus=bus,
    )
