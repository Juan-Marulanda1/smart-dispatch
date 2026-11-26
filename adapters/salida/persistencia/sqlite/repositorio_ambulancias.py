import sqlite3

from adapters.salida.persistencia.sqlite.mapeadores import (
    COLUMNAS_AMBULANCIA,
    ambulancia_a_fila,
    fila_a_ambulancia,
    sql_upsert,
)
from domain.entidades.ambulancia import Ambulancia
from domain.errores import RecursoNoEncontradoError
from domain.estados.estados_ambulancia import EstadoAmbulanciaNombre
from domain.puertos.salida import RepositorioAmbulanciasPort

_UPSERT = sql_upsert("ambulancias", COLUMNAS_AMBULANCIA)


class RepositorioAmbulanciasSqlite(RepositorioAmbulanciasPort):
    def __init__(self, conexion: sqlite3.Connection) -> None:
        self._conexion = conexion

    def obtener(self, id: str) -> Ambulancia:
        fila = self._conexion.execute("SELECT * FROM ambulancias WHERE id = ?", (id,)).fetchone()
        if fila is None:
            raise RecursoNoEncontradoError(f"Ambulancia {id} no encontrada.")
        return fila_a_ambulancia(fila)

    def listar(self) -> list[Ambulancia]:
        filas = self._conexion.execute("SELECT * FROM ambulancias ORDER BY rowid").fetchall()
        return [fila_a_ambulancia(f) for f in filas]

    def listar_disponibles(self) -> list[Ambulancia]:
        filas = self._conexion.execute(
            "SELECT * FROM ambulancias WHERE estado = ? ORDER BY rowid",
            (EstadoAmbulanciaNombre.DISPONIBLE.value,),
        ).fetchall()
        return [fila_a_ambulancia(f) for f in filas]

    def guardar(self, ambulancia: Ambulancia) -> None:
        self._conexion.execute(_UPSERT, ambulancia_a_fila(ambulancia))
