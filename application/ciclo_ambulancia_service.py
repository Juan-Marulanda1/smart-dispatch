from collections.abc import Callable
from datetime import datetime

from application.bus_eventos import BusEventos
from application.puertos.entrada import CicloAmbulanciaUseCase, ProcesarColaUseCase
from domain.entidades.ambulancia import Ambulancia
from domain.entidades.emergencia import Emergencia
from domain.eventos import AmbulanciaLiberada, EmergenciaCerrada, EstadoAmbulanciaCambiado
from domain.puertos.salida import (
    RelojPort,
    RepositorioAmbulanciasPort,
    RepositorioEmergenciasPort,
)

Transicion = Callable[[Ambulancia, Emergencia | None, datetime], None]


class CicloAmbulanciaService(CicloAmbulanciaUseCase):
    """Ciclo de vida de la ambulancia. El estado decide qué pasa con la emergencia asignada.

    Al liberar una unidad o terminar su mantenimiento, vuelve a intentar atender la cola.
    """

    def __init__(
        self,
        ambulancias: RepositorioAmbulanciasPort,
        emergencias: RepositorioEmergenciasPort,
        cola: ProcesarColaUseCase,
        bus: BusEventos,
        reloj: RelojPort,
    ) -> None:
        self._ambulancias = ambulancias
        self._emergencias = emergencias
        self._cola = cola
        self._bus = bus
        self._reloj = reloj

    def registrar_llegada_a_escena(self, ambulancia_id: str) -> None:
        self._aplicar(ambulancia_id, lambda a, e, t: a.llegar_a_escena())

    def iniciar_traslado(self, ambulancia_id: str) -> None:
        self._aplicar(ambulancia_id, lambda a, e, t: a.iniciar_traslado())

    def registrar_llegada_a_hospital(self, ambulancia_id: str) -> None:
        self._aplicar(ambulancia_id, lambda a, e, t: a.llegar_a_hospital(e))

    def liberar(self, ambulancia_id: str) -> None:
        ambulancia, emergencia = self._aplicar(ambulancia_id, lambda a, e, t: a.liberar(e, t))
        ahora = self._reloj.ahora()
        self._bus.publicar(AmbulanciaLiberada(ocurrido_en=ahora, ambulancia_id=ambulancia.id))
        if emergencia is not None:
            self._bus.publicar(
                EmergenciaCerrada(
                    ocurrido_en=ahora,
                    emergencia_id=emergencia.id,
                    ambulancia_id=ambulancia.id,
                )
            )
        self._cola.procesar_cola()

    def enviar_a_mantenimiento(self, ambulancia_id: str) -> None:
        self._aplicar(ambulancia_id, lambda a, e, t: a.enviar_a_mantenimiento())

    def finalizar_mantenimiento(self, ambulancia_id: str) -> None:
        self._aplicar(ambulancia_id, lambda a, e, t: a.finalizar_mantenimiento())
        self._cola.procesar_cola()

    def _aplicar(
        self, ambulancia_id: str, transicion: Transicion
    ) -> tuple[Ambulancia, Emergencia | None]:
        """Carga, aplica la transición, persiste ambos agregados y publica el cambio de estado."""
        ambulancia = self._ambulancias.obtener(ambulancia_id)
        emergencia = (
            self._emergencias.obtener(ambulancia.emergencia_asignada_id)
            if ambulancia.emergencia_asignada_id
            else None
        )
        anterior = ambulancia.estado.nombre
        ahora = self._reloj.ahora()

        transicion(ambulancia, emergencia, ahora)

        self._ambulancias.guardar(ambulancia)
        if emergencia is not None:
            self._emergencias.guardar(emergencia)
        self._bus.publicar(
            EstadoAmbulanciaCambiado(
                ocurrido_en=ahora,
                ambulancia_id=ambulancia.id,
                estado_anterior=anterior,
                estado_nuevo=ambulancia.estado.nombre,
            )
        )
        return ambulancia, emergencia
