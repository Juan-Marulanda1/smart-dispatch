import pytest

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
from application.asignador_hospital import AsignadorHospital
from application.bus_eventos import BusEventos
from application.ciclo_ambulancia_service import CicloAmbulanciaService
from application.consultas_service import ConsultasService
from application.despacho_service import DespachoService
from application.hospital_service import HospitalService
from application.registros import RegistroEstrategiasDespacho, RegistroEstrategiasHospital
from application.triaje_service import TriajeService
from bootstrap import construir_cadena_triaje
from domain.entidades.ambulancia import Ambulancia
from domain.entidades.hospital import Hospital
from domain.estrategias.despacho import EstrategiaCodigoAmarillo, EstrategiaCodigoRojo
from domain.estrategias.seleccion_hospital import (
    HospitalMasCercanoConCama,
    HospitalMasCercanoConUCI,
    SinHospitalDestino,
)
from domain.politicas.prioridad_cola import PoliticaPrioridadCola
from domain.value_objects import Especialidad, Gravedad, TipoAmbulancia, Ubicacion
from tests.dobles import ObservadorEspia, RelojFijo


@pytest.fixture
def reloj() -> RelojFijo:
    return RelojFijo()


@pytest.fixture
def espia() -> ObservadorEspia:
    return ObservadorEspia()


@pytest.fixture
def bus(espia) -> BusEventos:
    bus = BusEventos()
    bus.suscribir(espia)
    return bus


@pytest.fixture
def repo_ambulancias() -> RepositorioAmbulanciasMemoria:
    return RepositorioAmbulanciasMemoria(
        [
            Ambulancia("AMB-01", TipoAmbulancia.BASICA, Ubicacion(4.8143, -75.6946)),
            Ambulancia("AMB-02", TipoAmbulancia.MEDICALIZADA, Ubicacion(4.8394, -75.6700)),
            Ambulancia("AMB-03", TipoAmbulancia.MEDICALIZADA, Ubicacion(4.8087, -75.7050)),
        ]
    )


@pytest.fixture
def repo_emergencias() -> RepositorioEmergenciasMemoria:
    return RepositorioEmergenciasMemoria()


@pytest.fixture
def repo_hospitales() -> RepositorioHospitalesMemoria:
    """Emergencias de prueba en (4.82, -75.69): NORTE es el más cercano pero sin UCI."""
    return RepositorioHospitalesMemoria(
        [
            Hospital("H-NORTE", "Norte", Ubicacion(4.8205, -75.6905),
                     frozenset({Especialidad.GENERAL}), 2, 0),
            Hospital("H-CENTRAL", "Central", Ubicacion(4.8133, -75.6961),
                     frozenset({Especialidad.GENERAL, Especialidad.CARDIOLOGIA}), 2, 1),
            Hospital("H-PEDIATRICO", "Pediátrico", Ubicacion(4.8000, -75.7100),
                     frozenset({Especialidad.GENERAL, Especialidad.PEDIATRIA}), 1, 1),
        ]
    )


@pytest.fixture
def registro() -> RegistroEstrategiasDespacho:
    registro = RegistroEstrategiasDespacho()
    registro.registrar(Gravedad.ROJO, EstrategiaCodigoRojo())
    registro.registrar(Gravedad.AMARILLO, EstrategiaCodigoAmarillo())
    return registro


@pytest.fixture
def registro_hospitales() -> RegistroEstrategiasHospital:
    registro = RegistroEstrategiasHospital()
    registro.registrar(Gravedad.ROJO, HospitalMasCercanoConUCI())
    registro.registrar(Gravedad.AMARILLO, HospitalMasCercanoConCama())
    registro.registrar(Gravedad.VERDE, HospitalMasCercanoConCama())
    registro.registrar(Gravedad.NEGRO, SinHospitalDestino())
    return registro


@pytest.fixture
def asignador(repo_hospitales, registro_hospitales, bus, reloj) -> AsignadorHospital:
    return AsignadorHospital(repo_hospitales, registro_hospitales, bus, reloj)


@pytest.fixture
def uow() -> UnidadDeTrabajoMemoria:
    return UnidadDeTrabajoMemoria()


@pytest.fixture
def politica() -> PoliticaPrioridadCola:
    return PoliticaPrioridadCola()


@pytest.fixture
def triaje() -> TriajeService:
    return TriajeService(construir_cadena_triaje())


@pytest.fixture
def despacho(
    repo_ambulancias, repo_emergencias, registro, asignador, uow, triaje, politica, bus, reloj
) -> DespachoService:
    return DespachoService(
        repo_ambulancias, repo_emergencias, registro, asignador, uow, triaje, politica, bus, reloj
    )


@pytest.fixture
def ciclo(
    repo_ambulancias, repo_emergencias, repo_hospitales, uow, despacho, bus, reloj
) -> CicloAmbulanciaService:
    return CicloAmbulanciaService(
        repo_ambulancias, repo_emergencias, repo_hospitales, uow, despacho, bus, reloj
    )


@pytest.fixture
def hospitales(repo_emergencias, repo_hospitales, asignador, uow) -> HospitalService:
    return HospitalService(repo_emergencias, repo_hospitales, asignador, uow)


@pytest.fixture
def consultas(repo_emergencias, repo_hospitales, repo_ambulancias, politica, reloj) -> ConsultasService:
    return ConsultasService(
        repo_emergencias, repo_hospitales, repo_ambulancias, politica, reloj
    )
