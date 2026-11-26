from domain.eventos import EventoDominio
from domain.puertos.salida import ObservadorEventosPort


class BusEventos:
    """Observer (sujeto).

    Problema que resuelve: los casos de uso publican hechos sin saber quién los
    consume. Un observador que falla no impide que los demás reciban el evento
    ni rompe el caso de uso; el fallo queda en `errores_observadores`.
    """

    def __init__(self) -> None:
        self._observadores: list[ObservadorEventosPort] = []
        self.errores_observadores: list[tuple[ObservadorEventosPort, Exception]] = []

    def suscribir(self, observador: ObservadorEventosPort) -> None:
        self._observadores.append(observador)

    def publicar(self, evento: EventoDominio) -> None:
        for observador in self._observadores:
            try:
                observador.manejar(evento)
            except Exception as error:  # aislamiento deliberado entre observadores
                self.errores_observadores.append((observador, error))
