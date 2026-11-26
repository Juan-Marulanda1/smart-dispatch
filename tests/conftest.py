import pytest

from adapters.salida.persistencia.memoria.repositorio_ambulancias import (
    RepositorioAmbulanciasMemoria,
)
from adapters.salida.persistencia.memoria.repositorio_emergencias import (
    RepositorioEmergenciasMemoria,
)
from application.bus_eventos import BusEventos
from application.ciclo_ambulancia_service import CicloAmbulanciaService
from application.despacho_service import DespachoService
from application.registros import RegistroEstrategiasDespacho
from domain.entidades.ambulancia import Ambulancia
from domain.estrategias.despacho import EstrategiaCodigoAmarillo, EstrategiaCodigoRojo
from domain.value_objects import Gravedad, TipoAmbulancia, Ubicacion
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
def registro() -> RegistroEstrategiasDespacho:
    registro = RegistroEstrategiasDespacho()
    registro.registrar(Gravedad.ROJO, EstrategiaCodigoRojo())
    registro.registrar(Gravedad.AMARILLO, EstrategiaCodigoAmarillo())
    return registro


@pytest.fixture
def despacho(repo_ambulancias, repo_emergencias, registro, bus, reloj) -> DespachoService:
    return DespachoService(repo_ambulancias, repo_emergencias, registro, bus, reloj)


@pytest.fixture
def ciclo(repo_ambulancias, repo_emergencias, bus, reloj) -> CicloAmbulanciaService:
    return CicloAmbulanciaService(repo_ambulancias, repo_emergencias, bus, reloj)

