"""Fábricas de persistencia: cada una arma los repositorios y la unidad de trabajo de un
tipo de almacenamiento. Forma parte del composition root (conoce clases concretas)."""
from collections.abc import Callable
from dataclasses import dataclass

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
from datos_iniciales import flota_inicial, hospitales_iniciales
from domain.puertos.salida import (
    RepositorioAmbulanciasPort,
    RepositorioEmergenciasPort,
    RepositorioHospitalesPort,
    UnidadDeTrabajoPort,
)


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


FABRICAS_PERSISTENCIA: dict[str, Callable[[str], Repositorios]] = {
    "memoria": _repos_memoria,
    "sqlite": _repos_sqlite,
}
