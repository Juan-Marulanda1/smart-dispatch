import sqlite3

from adapters.salida.persistencia.sqlite.mapeadores import (
    COLUMNAS_EMERGENCIA,
    emergencia_a_fila,
    fila_a_emergencia,
    sql_upsert,
)
from domain.entidades.emergencia import Emergencia
from domain.errores import RecursoNoEncontradoError
from domain.estados.estados_emergencia import EstadoEmergenciaNombre
from domain.puertos.salida import RepositorioEmergenciasPort

_UPSERT = sql_upsert("emergencias", COLUMNAS_EMERGENCIA)
_CONTADOR = "emergencias"


class RepositorioEmergenciasSqlite(RepositorioEmergenciasPort):
    def __init__(self, conexion: sqlite3.Connection) -> None:
        self._conexion = conexion

    def obtener(self, id: str) -> Emergencia:
        fila = self._conexion.execute("SELECT * FROM emergencias WHERE id = ?", (id,)).fetchone()
        if fila is None:
            raise RecursoNoEncontradoError(f"Emergencia {id} no encontrada.")
        return fila_a_emergencia(fila)

    def listar(self) -> list[Emergencia]:
        filas = self._conexion.execute("SELECT * FROM emergencias ORDER BY rowid").fetchall()
        return [fila_a_emergencia(f) for f in filas]

    def listar_en_espera(self) -> list[Emergencia]:
        filas = self._conexion.execute(
            "SELECT * FROM emergencias WHERE estado = ? ORDER BY rowid",
            (EstadoEmergenciaNombre.EN_ESPERA.value,),
        ).fetchall()
        return [fila_a_emergencia(f) for f in filas]

    def guardar(self, emergencia: Emergencia) -> None:
        self._conexion.execute(_UPSERT, emergencia_a_fila(emergencia))

    def siguiente_id(self) -> str:
        """Contador persistente en la base: sobrevive a reinicios y no reutiliza ids."""
        self._conexion.execute(
            "INSERT INTO contadores (nombre, valor) VALUES (?, 1) "
            "ON CONFLICT(nombre) DO UPDATE SET valor = valor + 1",
            (_CONTADOR,),
        )
        fila = self._conexion.execute(
            "SELECT valor FROM contadores WHERE nombre = ?", (_CONTADOR,)
        ).fetchone()
        return f"EMG-{fila['valor']:04d}"
