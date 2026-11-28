from collections.abc import Callable

from application.puertos.entrada import (
    CicloAmbulanciaUseCase,
    EstadoSimulacionDTO,
    SimularTiempoUseCase,
)
from domain.entidades.ambulancia import Ambulancia
from domain.estados.estados_ambulancia import EstadoAmbulanciaNombre
from domain.puertos.salida import (
    RelojAvanzablePort,
    RepositorioAmbulanciasPort,
    RepositorioEmergenciasPort,
    RepositorioHospitalesPort,
    UnidadDeTrabajoPort,
)
from domain.value_objects import TipoAmbulancia

Accion = Callable[[CicloAmbulanciaUseCase, str], None]

# Qué transición del ciclo corresponde cuando la unidad termina lo que hace en cada estado.
# Es un registro (no un if/elif): DISPONIBLE y EN_MANTENIMIENTO no tienen entrada → no se tocan.
ACCION_AL_TERMINAR: dict[EstadoAmbulanciaNombre, Accion] = {
    EstadoAmbulanciaNombre.EN_CAMINO: lambda c, i: c.registrar_llegada_a_escena(i),
    EstadoAmbulanciaNombre.EN_ESCENA: lambda c, i: c.iniciar_traslado(i),
    EstadoAmbulanciaNombre.TRASLADANDO: lambda c, i: c.registrar_llegada_a_hospital(i),
    EstadoAmbulanciaNombre.EN_HOSPITAL: lambda c, i: c.liberar(i),
}

VELOCIDAD_KMH: dict[TipoAmbulancia, float] = {
    TipoAmbulancia.BASICA: 40.0,
    TipoAmbulancia.MEDICALIZADA: 60.0,
}


class SimulacionService(SimularTiempoUseCase):
    """Orquesta el paso del tiempo simulado sobre la flota.

    Problema que resuelve: sin esto cada cambio de estado exigía un clic manual. Cada
    ambulancia se mueve hacia el `destino` que le indica su State y, al llegar y cumplir
    su espera, se dispara la transición del ciclo (que ya publica eventos y atiende la cola).
    """

    def __init__(
        self,
        ambulancias: RepositorioAmbulanciasPort,
        emergencias: RepositorioEmergenciasPort,
        hospitales: RepositorioHospitalesPort,
        unidad_de_trabajo: UnidadDeTrabajoPort,
        ciclo: CicloAmbulanciaUseCase,
        reloj: RelojAvanzablePort,
        velocidades_kmh: dict[TipoAmbulancia, float] | None = None,
        acciones: dict[EstadoAmbulanciaNombre, Accion] | None = None,
    ) -> None:
        self._ambulancias = ambulancias
        self._emergencias = emergencias
        self._hospitales = hospitales
        self._uow = unidad_de_trabajo
        self._ciclo = ciclo
        self._reloj = reloj
        self._velocidades = velocidades_kmh if velocidades_kmh is not None else VELOCIDAD_KMH
        self._acciones = acciones if acciones is not None else ACCION_AL_TERMINAR
        self._espera_restante: dict[tuple[str, EstadoAmbulanciaNombre], float] = {}

    def estado(self) -> EstadoSimulacionDTO:
        return EstadoSimulacionDTO(hora_simulada=self._reloj.ahora())

    def avanzar(self, segundos: float) -> EstadoSimulacionDTO:
        self._reloj.avanzar(segundos)
        for ambulancia in self._ambulancias.listar():
            self._avanzar_ambulancia(ambulancia, segundos)
        return self.estado()

    def _avanzar_ambulancia(self, ambulancia: Ambulancia, segundos: float) -> None:
        nombre = ambulancia.estado.nombre
        accion = self._acciones.get(nombre)
        if accion is None:  # sin actividad automática (disponible, en mantenimiento)
            return
        if not self._mover(ambulancia, segundos):
            return
        clave = (ambulancia.id, nombre)
        restante = self._espera_restante.get(clave, ambulancia.estado.espera_en_destino_s())
        restante -= segundos
        if restante > 0:
            self._espera_restante[clave] = restante
            return
        self._espera_restante.pop(clave, None)
        accion(self._ciclo, ambulancia.id)

    def _mover(self, ambulancia: Ambulancia, segundos: float) -> bool:
        """Desplaza la unidad hacia su destino; devuelve True si ya está en él."""
        with self._uow:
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
            destino = ambulancia.estado.destino(emergencia, hospital)
            if destino is None:
                return True
            km = self._velocidades[ambulancia.tipo] * segundos / 3600
            ambulancia.ubicacion = ambulancia.ubicacion.mover_hacia(destino, km)
            self._ambulancias.guardar(ambulancia)
            return ambulancia.ubicacion == destino
