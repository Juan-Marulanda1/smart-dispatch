from collections.abc import Callable
from datetime import datetime

from application.bus_eventos import BusEventos
from application.puertos.entrada import CicloAmbulanciaUseCase, ProcesarColaUseCase
from domain.entidades.ambulancia import Ambulancia
from domain.entidades.emergencia import Emergencia
from domain.entidades.hospital import Hospital
from domain.eventos import AmbulanciaLiberada, EmergenciaCerrada, EstadoAmbulanciaCambiado
from domain.puertos.salida import (
    RelojPort,
    RepositorioAmbulanciasPort,
    RepositorioEmergenciasPort,
    RepositorioHospitalesPort,
    UnidadDeTrabajoPort,
)

Transicion = Callable[[Ambulancia, Emergencia | None, Hospital | None, datetime], None]


class CicloAmbulanciaService(CicloAmbulanciaUseCase):
    """Ciclo de vida de la ambulancia. El estado decide qué pasa con la emergencia asignada.

    Al liberar una unidad o terminar su mantenimiento, vuelve a intentar atender la cola.
    """

    def __init__(
        self,
        ambulancias: RepositorioAmbulanciasPort,
        emergencias: RepositorioEmergenciasPort,
        hospitales: RepositorioHospitalesPort,
        unidad_de_trabajo: UnidadDeTrabajoPort,
        cola: ProcesarColaUseCase,
        bus: BusEventos,
        reloj: RelojPort,
    ) -> None:
        self._ambulancias = ambulancias
        self._emergencias = emergencias
        self._hospitales = hospitales
        self._uow = unidad_de_trabajo
        self._cola = cola
        self._bus = bus
        self._reloj = reloj

    def registrar_llegada_a_escena(self, ambulancia_id: str) -> None:
        self._aplicar(ambulancia_id, lambda a, e, h, t: a.llegar_a_escena())

    def iniciar_traslado(self, ambulancia_id: str) -> None:
        self._aplicar(ambulancia_id, lambda a, e, h, t: a.iniciar_traslado())

    def registrar_llegada_a_hospital(self, ambulancia_id: str) -> None:
        self._aplicar(ambulancia_id, lambda a, e, h, t: a.llegar_a_hospital(e, h))

    def liberar(self, ambulancia_id: str) -> None:
        ambulancia, emergencia = self._aplicar(ambulancia_id, self._liberar_y_devolver_cama)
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
        self._aplicar(ambulancia_id, lambda a, e, h, t: a.enviar_a_mantenimiento())

    def finalizar_mantenimiento(self, ambulancia_id: str) -> None:
        self._aplicar(ambulancia_id, lambda a, e, h, t: a.finalizar_mantenimiento())
        self._cola.procesar_cola()

    def _liberar_y_devolver_cama(
        self, ambulancia: Ambulancia, emergencia: Emergencia | None,
        hospital: Hospital | None, ahora: datetime,
    ) -> None:
        devolver_cama = ambulancia.estado.libera_cama_reservada()
        ambulancia.liberar(emergencia, ahora)
        if hospital is not None and devolver_cama:
            # Atendido en sitio: el paciente nunca llegó, se devuelve la cama reservada.
            hospital.liberar_cama(emergencia.requiere_uci)
            self._hospitales.guardar(hospital)

    def _aplicar(
        self, ambulancia_id: str, transicion: Transicion
    ) -> tuple[Ambulancia, Emergencia | None]:
        """Carga, transiciona y persiste todo en una unidad de trabajo; luego publica el cambio."""
        ahora = self._reloj.ahora()
        with self._uow:
            ambulancia = self._ambulancias.obtener(ambulancia_id)
            emergencia = (
                self._emergencias.obtener(ambulancia.emergencia_asignada_id)
                if ambulancia.emergencia_asignada_id
                else None
            )
            hospital = (
                self._hospitales.obtener(emergencia.hospital_destino_id)
                if emergencia is not None and emergencia.hospital_destino_id
                else None
            )
            anterior = ambulancia.estado.nombre

            transicion(ambulancia, emergencia, hospital, ahora)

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
