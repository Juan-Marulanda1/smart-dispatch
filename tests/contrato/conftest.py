"""Una sola batería de tests de contrato se ejecuta contra TODAS las implementaciones
de los puertos de persistencia (argumento de LSP: son intercambiables)."""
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


def _memoria(tmp_path):
    yield (
        RepositorioAmbulanciasMemoria(),
        RepositorioEmergenciasMemoria(),
        RepositorioHospitalesMemoria(),
        UnidadDeTrabajoMemoria(),
    )


def _sqlite(tmp_path):
    conexion = crear_conexion(tmp_path / "contrato.db")
    try:
        yield (
            RepositorioAmbulanciasSqlite(conexion),
            RepositorioEmergenciasSqlite(conexion),
            RepositorioHospitalesSqlite(conexion),
            UnidadDeTrabajoSqlite(conexion),
        )
    finally:
        conexion.close()


@pytest.fixture(params=[_memoria, _sqlite], ids=["memoria", "sqlite"])
def repos(request, tmp_path):
    yield from request.param(tmp_path)


@pytest.fixture
def ambulancias(repos):
    return repos[0]


@pytest.fixture
def emergencias(repos):
    return repos[1]


@pytest.fixture
def hospitales(repos):
    return repos[2]


@pytest.fixture
def uow(repos):
    return repos[3]
