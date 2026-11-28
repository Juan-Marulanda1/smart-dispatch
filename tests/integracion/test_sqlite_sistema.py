from contextlib import closing

import pytest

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
from application.asignador_hospital import AsignadorHospital
from application.despacho_service import DespachoService
from application.puertos.entrada import RegistrarEmergenciaComando
from bootstrap import construir_sistema
from datos_iniciales import flota_inicial, hospitales_iniciales
from domain.errores import DatosInvalidosError
from domain.value_objects import Gravedad
from tests.dobles import RelojFijo


def amarilla(paciente="P"):
    return RegistrarEmergenciaComando(paciente, 4.82, -75.69, Gravedad.AMARILLO)


def sistema_sqlite(ruta):
    return construir_sistema("sqlite", reloj=RelojFijo(), ruta_db=str(ruta))


def test_la_cola_de_pendientes_sobrevive_a_un_reinicio(tmp_path):
    ruta = tmp_path / "despacho.db"
    primero = sistema_sqlite(ruta)
    resultados = [primero.registrar_emergencia.ejecutar(amarilla(f"P{i}")) for i in range(8)]
    pendiente = resultados[-1]
    assert pendiente.ambulancia_id is None  # 7 ambulancias, la octava espera

    segundo = sistema_sqlite(ruta)  # sistema nuevo sobre el mismo archivo
    pendientes = segundo.listar_pendientes.ejecutar()
    assert [p.emergencia_id for p in pendientes] == [pendiente.emergencia_id]

    # y sigue funcionando: liberar una unidad asigna la pendiente
    libre = resultados[0].ambulancia_id
    segundo.ciclo_ambulancia.registrar_llegada_a_escena(libre)
    segundo.ciclo_ambulancia.liberar(libre)
    assert segundo.listar_pendientes.ejecutar() == []


def test_los_ids_continuan_tras_reiniciar(tmp_path):
    ruta = tmp_path / "ids.db"
    sistema_sqlite(ruta).registrar_emergencia.ejecutar(amarilla())
    nuevo = sistema_sqlite(ruta).registrar_emergencia.ejecutar(amarilla())
    assert nuevo.emergencia_id == "EMG-0002"


def test_la_base_vacia_se_siembra_una_sola_vez(tmp_path):
    ruta = tmp_path / "semilla.db"
    sistema_sqlite(ruta)
    segundo = sistema_sqlite(ruta)
    assert len(segundo.listar_hospitales.listar_hospitales()) == len(hospitales_iniciales())
<<<<<<< HEAD
    conexion = crear_conexion(ruta)
    assert len(RepositorioAmbulanciasSqlite(conexion).listar()) == len(flota_inicial())
=======
    with closing(crear_conexion(ruta)) as conexion:
        assert len(RepositorioAmbulanciasSqlite(conexion).listar()) == len(flota_inicial())
>>>>>>> 5dffd6c787e493aab44adf636ab261996fd8414d


def test_las_camas_reservadas_persisten(tmp_path):
    ruta = tmp_path / "camas.db"
    sistema_sqlite(ruta).registrar_emergencia.ejecutar(
        RegistrarEmergenciaComando("Rojo", 4.836, -75.679, Gravedad.ROJO)
    )
    hospitales = {h.id: h for h in sistema_sqlite(ruta).listar_hospitales.listar_hospitales()}
    assert hospitales["HOS-02"].camas_uci_disponibles == 2


def test_el_entorno_elige_la_persistencia_y_el_archivo(tmp_path, monkeypatch):
    ruta = tmp_path / "entorno.db"
    monkeypatch.setenv("SMART_DISPATCH_PERSISTENCIA", "sqlite")
    monkeypatch.setenv("SMART_DISPATCH_DB", str(ruta))
    construir_sistema(reloj=RelojFijo())
    assert ruta.exists()


def test_por_defecto_usa_memoria_y_no_crea_archivos(tmp_path, monkeypatch):
    monkeypatch.delenv("SMART_DISPATCH_PERSISTENCIA", raising=False)
    monkeypatch.chdir(tmp_path)
    construir_sistema(reloj=RelojFijo())
    assert list(tmp_path.iterdir()) == []


def test_persistencia_desconocida_es_un_dato_invalido():
    with pytest.raises(DatosInvalidosError):
        construir_sistema("mongodb")


class _EmergenciasQueFalla(RepositorioEmergenciasSqlite):
    def guardar(self, emergencia):
        raise RuntimeError("disco lleno")


def test_un_fallo_a_mitad_del_despacho_deshace_los_tres_agregados(
<<<<<<< HEAD
    tmp_path, registro, registro_hospitales, triaje, politica, bus, reloj
):
    conexion = crear_conexion(tmp_path / "atomico.db")
=======
    request, tmp_path, registro, registro_hospitales, triaje, politica, bus, reloj
):
    conexion = crear_conexion(tmp_path / "atomico.db")
    request.addfinalizer(conexion.close)
>>>>>>> 5dffd6c787e493aab44adf636ab261996fd8414d
    ambulancias = RepositorioAmbulanciasSqlite(conexion)
    hospitales = RepositorioHospitalesSqlite(conexion)
    for a in flota_inicial():
        ambulancias.guardar(a)
    for h in hospitales_iniciales():
        hospitales.guardar(h)
    asignador = AsignadorHospital(hospitales, registro_hospitales, bus, reloj)
    despacho = DespachoService(
        ambulancias, _EmergenciasQueFalla(conexion), registro, asignador,
        UnidadDeTrabajoSqlite(conexion), triaje, politica, bus, reloj,
    )

    with pytest.raises(RuntimeError):
        despacho.ejecutar(RegistrarEmergenciaComando("Rojo", 4.836, -75.679, Gravedad.ROJO))

    # ni la ambulancia quedó ocupada ni la cama UCI reservada
    assert len(ambulancias.listar_disponibles()) == len(flota_inicial())
    assert hospitales.obtener("HOS-02").camas_uci_disponibles == 3
