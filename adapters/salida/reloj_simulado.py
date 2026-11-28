from datetime import datetime, timedelta

from domain.puertos.salida import RelojAvanzablePort


class RelojSimuladoAdapter(RelojAvanzablePort):
    """Reloj controlable: la hora solo cambia cuando se llama a `avanzar`.

    Problema que resuelve: la simulación necesita acelerar y pausar el tiempo sin
    tocar `datetime.now()`; al ser un adaptador del RelojPort, ningún servicio se entera.
    """

    def __init__(self, inicio: datetime | None = None) -> None:
        self._ahora = inicio if inicio is not None else datetime.now()

    def ahora(self) -> datetime:
        return self._ahora

    def avanzar(self, segundos: float) -> None:
        self._ahora += timedelta(seconds=segundos)
