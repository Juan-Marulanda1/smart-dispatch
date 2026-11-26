import sqlite3

from adapters.salida.persistencia.sqlite.mapeadores import (
    COLUMNAS_HOSPITAL,
    fila_a_hospital,
    hospital_a_fila,
    sql_upsert,
)
from domain.entidades.hospital import Hospital
from domain.errores import RecursoNoEncontradoError
from domain.puertos.salida import RepositorioHospitalesPort

_UPSERT = sql_upsert("hospitales", COLUMNAS_HOSPITAL)


class RepositorioHospitalesSqlite(RepositorioHospitalesPort):
    def __init__(self, conexion: sqlite3.Connection) -> None:
        self._conexion = conexion

    def obtener(self, id: str) -> Hospital:
        fila = self._conexion.execute("SELECT * FROM hospitales WHERE id = ?", (id,)).fetchone()
        if fila is None:
            raise RecursoNoEncontradoError(f"Hospital {id} no encontrado.")
        return fila_a_hospital(fila)

    def listar(self) -> list[Hospital]:
        filas = self._conexion.execute("SELECT * FROM hospitales ORDER BY rowid").fetchall()
        return [fila_a_hospital(f) for f in filas]

    def guardar(self, hospital: Hospital) -> None:
        self._conexion.execute(_UPSERT, hospital_a_fila(hospital))
