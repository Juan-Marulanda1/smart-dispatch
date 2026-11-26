import sqlite3
from pathlib import Path

_ESQUEMA = Path(__file__).with_name("esquema.sql")


def crear_conexion(ruta: str | Path) -> sqlite3.Connection:
    """Abre la base (o ":memory:"), aplica el esquema si no existe y configura filas.

    `isolation_level=None` = autocommit: las transacciones las controla de forma
    explícita la unidad de trabajo (BEGIN/COMMIT/ROLLBACK).
    `check_same_thread=False` permite usarla desde el hilo de la API; el acceso
    concurrente real queda como limitación documentada.
    """
    conexion = sqlite3.connect(str(ruta), isolation_level=None, check_same_thread=False)
    conexion.row_factory = sqlite3.Row
    conexion.executescript(_ESQUEMA.read_text(encoding="utf-8"))
    return conexion
