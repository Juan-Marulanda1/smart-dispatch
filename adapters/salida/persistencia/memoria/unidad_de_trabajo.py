from domain.puertos.salida import UnidadDeTrabajoPort


class UnidadDeTrabajoMemoria(UnidadDeTrabajoPort):
    """No-op: en memoria no hay transacción. Limitación documentada: un fallo a mitad
    de una operación NO deshace las escrituras previas (SQLite sí)."""

    def __enter__(self) -> "UnidadDeTrabajoMemoria":
        return self

    def __exit__(self, tipo_exc, valor_exc, traza) -> None:
        return None
