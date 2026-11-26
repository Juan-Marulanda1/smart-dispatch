"""Composition root: único lugar que conoce las clases concretas y arma todo por inyección."""
import os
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
from adapters.salida.persistencia.memoria.repositorio_hospitales import (
    RepositorioHospitalesMemoria,
)
from adapters.salida.persistencia.memoria.unidad_de_trabajo import UnidadDeTrabajoMemoria
from adapters.salida.persistencia.sqlite.conexion import crear_conexion
from adapters.salida.persistencia.sqlite.repositorio_ambulancias import (
    RepositorioAmbulanciasSqlite,
)
from adapters.salida.persistencia.sqlite.repositorio_emergencias import (
    RepositorioEmergenciasSqlite,
)
from adapters.salida.persistencia.sqlite.repositorio_hospitales import (
    RepositorioHospitalesSqlite,
)
from adapters.salida.persistencia.sqlite.unidad_de_trabajo import UnidadDeTrabajoSqlite
from adapters.salida.reloj_sistema import RelojSistemaAdapter
from application.asignador_hospital import AsignadorHospital
from application.bus_eventos import BusEventos
from application.ciclo_ambulancia_service import CicloAmbulanciaService
from application.consultas_service import ConsultasService
from application.despacho_service import DespachoService
from application.hospital_service import HospitalService
from application.puertos.entrada import (
    CancelarEmergenciaUseCase,
    CicloAmbulanciaUseCase,
    ConsultarAmbulanciasUseCase,
    ConsultarEmergenciasUseCase,
    EvaluarTriajeUseCase,
    LiberarCamaUseCase,
    ListarHospitalesUseCase,
    ListarPendientesUseCase,
    ReasignarHospitalUseCase,
    RegistrarEmergenciaUseCase,
)
from application.registros import RegistroEstrategiasDespacho, RegistroEstrategiasHospital
from application.triaje_service import TriajeService
from datos_iniciales import flota_inicial, hospitales_iniciales
from domain.errores import DatosInvalidosError
from domain.estrategias.despacho import (
    EstrategiaCodigoAmarillo,
    EstrategiaCodigoNegro,
    EstrategiaCodigoRojo,
    EstrategiaCodigoVerde,
)
from domain.estrategias.seleccion_hospital import (
    HospitalMasCercanoConCama,
    HospitalMasCercanoConUCI,
    SinHospitalDestino,
)
from domain.politicas.prioridad_cola import PoliticaPrioridadCola
from domain.puertos.salida import (
    RelojPort,
    RepositorioAmbulanciasPort,
    RepositorioEmergenciasPort,
    RepositorioHospitalesPort,
    UnidadDeTrabajoPort,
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
    reasignar_hospital: ReasignarHospitalUseCase
    liberar_cama: LiberarCamaUseCase
    listar_hospitales: ListarHospitalesUseCase
    consultar_emergencias: ConsultarEmergenciasUseCase
    consultar_ambulancias: ConsultarAmbulanciasUseCase
    bus: BusEventos


@dataclass
class Repositorios:
    ambulancias: RepositorioAmbulanciasPort
    emergencias: RepositorioEmergenciasPort
    hospitales: RepositorioHospitalesPort
    unidad_de_trabajo: UnidadDeTrabajoPort


def _repos_memoria(ruta_db: str) -> Repositorios:
    return Repositorios(
        RepositorioAmbulanciasMemoria(flota_inicial()),
        RepositorioEmergenciasMemoria(),
        RepositorioHospitalesMemoria(hospitales_iniciales()),
        UnidadDeTrabajoMemoria(),
    )


def _repos_sqlite(ruta_db: str) -> Repositorios:
    conexion = crear_conexion(ruta_db)
    ambulancias = RepositorioAmbulanciasSqlite(conexion)
    hospitales = RepositorioHospitalesSqlite(conexion)
    if not ambulancias.listar():  # base vacía: se siembra con los datos iniciales
        for ambulancia in flota_inicial():
            ambulancias.guardar(ambulancia)
    if not hospitales.listar():
        for hospital in hospitales_iniciales():
            hospitales.guardar(hospital)
    return Repositorios(
        ambulancias,
        RepositorioEmergenciasSqlite(conexion),
        hospitales,
        UnidadDeTrabajoSqlite(conexion),
    )


_FABRICAS_PERSISTENCIA: dict[str, Callable[[str], Repositorios]] = {
    "memoria": _repos_memoria,
    "sqlite": _repos_sqlite,
}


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


def construir_sistema(
    persistencia: str | None = None,
    reloj: RelojPort | None = None,
    ruta_db: str | None = None,
) -> Sistema:
    """Sin argumentos usa SMART_DISPATCH_PERSISTENCIA (por defecto memoria) y
    SMART_DISPATCH_DB (por defecto smart_dispatch.db)."""
    persistencia = persistencia or os.environ.get("SMART_DISPATCH_PERSISTENCIA", "memoria")
    ruta_db = ruta_db or os.environ.get("SMART_DISPATCH_DB", "smart_dispatch.db")
    try:
        fabrica = _FABRICAS_PERSISTENCIA[persistencia]
    except KeyError:
        raise DatosInvalidosError(f"Persistencia no soportada: {persistencia}") from None
    repos = fabrica(ruta_db)
    reloj = reloj or RelojSistemaAdapter()

    estrategias = RegistroEstrategiasDespacho()
    estrategias.registrar(Gravedad.ROJO, EstrategiaCodigoRojo())
    estrategias.registrar(Gravedad.AMARILLO, EstrategiaCodigoAmarillo())
    estrategias.registrar(Gravedad.VERDE, EstrategiaCodigoVerde())
    estrategias.registrar(Gravedad.NEGRO, EstrategiaCodigoNegro())

    estrategias_hospital = RegistroEstrategiasHospital()
    estrategias_hospital.registrar(Gravedad.ROJO, HospitalMasCercanoConUCI())
    estrategias_hospital.registrar(Gravedad.AMARILLO, HospitalMasCercanoConCama())
    estrategias_hospital.registrar(Gravedad.VERDE, HospitalMasCercanoConCama())
    estrategias_hospital.registrar(Gravedad.NEGRO, SinHospitalDestino())

    bus = BusEventos()
    bus.suscribir(HospitalNotificadorAdapter())
    bus.suscribir(AuditoriaLogAdapter())

    triaje = TriajeService(construir_cadena_triaje())
    politica_cola = PoliticaPrioridadCola()
    asignador = AsignadorHospital(repos.hospitales, estrategias_hospital, bus, reloj)
    despacho = DespachoService(
        repos.ambulancias, repos.emergencias, estrategias, asignador,
        repos.unidad_de_trabajo, triaje, politica_cola, bus, reloj,
    )
    hospitales = HospitalService(
        repos.emergencias, repos.hospitales, asignador, repos.unidad_de_trabajo
    )
    consultas = ConsultasService(
        repos.emergencias, repos.hospitales, repos.ambulancias, politica_cola, reloj
    )
    return Sistema(
        registrar_emergencia=despacho,
        cancelar_emergencia=despacho,
        ciclo_ambulancia=CicloAmbulanciaService(
            repos.ambulancias, repos.emergencias, repos.hospitales,
            repos.unidad_de_trabajo, despacho, bus, reloj,
        ),
        listar_pendientes=consultas,
        evaluar_triaje=triaje,
        reasignar_hospital=hospitales,
        liberar_cama=hospitales,
        listar_hospitales=consultas,
        consultar_emergencias=consultas,
        consultar_ambulancias=consultas,
        bus=bus,
    )
