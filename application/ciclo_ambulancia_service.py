from application.bus_eventos import BusEventos
from application.puertos.entrada import LiberarAmbulanciaUseCase
from domain.eventos import AmbulanciaLiberada
from domain.puertos.salida import RelojPort, RepositorioAmbulanciasPort


class CicloAmbulanciaService(LiberarAmbulanciaUseCase):
    """Casos de uso sobre el ciclo de vida de la ambulancia (crece en la Fase 2)."""

    def __init__(
        self,
        ambulancias: RepositorioAmbulanciasPort,
        bus: BusEventos,
        reloj: RelojPort,
    ) -> None:
        self._ambulancias = ambulancias
        self._bus = bus
        self._reloj = reloj

    def ejecutar(self, ambulancia_id: str) -> None:
        ambulancia = self._ambulancias.obtener(ambulancia_id)
        ambulancia.finalizar_servicio()
        self._ambulancias.guardar(ambulancia)
        self._bus.publicar(
            AmbulanciaLiberada(ocurrido_en=self._reloj.ahora(), ambulancia_id=ambulancia.id)
        )
