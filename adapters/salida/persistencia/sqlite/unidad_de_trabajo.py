import sqlite3

from domain.puertos.salida import UnidadDeTrabajoPort


class UnidadDeTrabajoSqlite(UnidadDeTrabajoPort):
    """Transacción SQLite re-entrante: solo el bloque más externo hace BEGIN/COMMIT/ROLLBACK.

    Si un bloque interno falla, la transacción queda marcada y se deshace al salir
    del externo aunque este capture la excepción.
    """

    def __init__(self, conexion: sqlite3.Connection) -> None:
        self._conexion = conexion
        self._profundidad = 0
        self._fallo = False

    def __enter__(self) -> "UnidadDeTrabajoSqlite":
        if self._profundidad == 0:
            self._conexion.execute("BEGIN")
        self._profundidad += 1
        return self

    def __exit__(self, tipo_exc, valor_exc, traza) -> None:
        self._profundidad -= 1
        self._fallo = self._fallo or tipo_exc is not None
        if self._profundidad == 0:
            self._conexion.execute("ROLLBACK" if self._fallo else "COMMIT")
            self._fallo = False
        return None
