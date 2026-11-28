from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from domain.errores import TransicionInvalidaError

if TYPE_CHECKING:
    from domain.entidades.ambulancia import Ambulancia
    from domain.entidades.emergencia import Emergencia
    from domain.entidades.hospital import Hospital
    from domain.value_objects import Ubicacion

SEGUNDOS_ATENCION_EN_ESCENA = 120  # tiempo simulado de atención al paciente antes del traslado
SEGUNDOS_ENTREGA_EN_HOSPITAL = 180  # tiempo simulado de entrega del paciente en el hospital


class EstadoAmbulanciaNombre(Enum):
    DISPONIBLE = "DISPONIBLE"
    EN_CAMINO = "EN_CAMINO"
    EN_ESCENA = "EN_ESCENA"
    TRASLADANDO = "TRASLADANDO"
    EN_HOSPITAL = "EN_HOSPITAL"
    EN_MANTENIMIENTO = "EN_MANTENIMIENTO"


class EstadoAmbulancia(ABC):
    """Patrón State: el estado actual decide qué transiciones son válidas.

    Problema que resuelve: evita `if estado == ...` repartidos por el código.
    La base rechaza TODAS las transiciones con TransicionInvalidaError; cada
    estado concreto sobrescribe solo las que sí permite (LSP: el contrato de la
    base ya dice que puede lanzar). Las transiciones que afectan a la emergencia
    (`llegar_a_hospital`, `liberar`) reciben la emergencia, así el propio estado
    decide qué le pasa, sin `if` en el servicio.
    """

    @property
    @abstractmethod
    def nombre(self) -> EstadoAmbulanciaNombre: ...

    def permite_asignacion(self) -> bool:
        return False

    def destino(
        self, emergencia: "Emergencia | None", hospital: "Hospital | None"
    ) -> "Ubicacion | None":
        """Hacia dónde debe desplazarse la unidad en este estado (None = no se mueve)."""
        return None

    def espera_en_destino_s(self) -> int:
        """Segundos simulados que la unidad permanece en el destino antes de avanzar de estado."""
        return 0

    def asignar(self, ambulancia: "Ambulancia") -> None:
        self._rechazar("asignar", ambulancia)

    def llegar_a_escena(self, ambulancia: "Ambulancia") -> None:
        self._rechazar("registrar llegada a escena", ambulancia)

    def iniciar_traslado(self, ambulancia: "Ambulancia") -> None:
        self._rechazar("iniciar traslado", ambulancia)

    def libera_cama_reservada(self) -> bool:
        """True si, al liberar desde este estado, el paciente nunca llegó al hospital
        y por tanto la cama reservada debe devolverse."""
        return False

    def llegar_a_hospital(
        self,
        ambulancia: "Ambulancia",
        emergencia: "Emergencia | None",
        hospital: "Hospital | None",
    ) -> None:
        self._rechazar("registrar llegada a hospital", ambulancia)

    def liberar(
        self, ambulancia: "Ambulancia", emergencia: "Emergencia | None", ahora: datetime
    ) -> None:
        self._rechazar("liberar", ambulancia)

    def enviar_a_mantenimiento(self, ambulancia: "Ambulancia") -> None:
        self._rechazar("enviar a mantenimiento", ambulancia)

    def finalizar_mantenimiento(self, ambulancia: "Ambulancia") -> None:
        self._rechazar("finalizar mantenimiento", ambulancia)

    def _rechazar(self, accion: str, ambulancia: "Ambulancia") -> None:
        raise TransicionInvalidaError(
            f"No se puede {accion}: {ambulancia.id} está {self.nombre.value}"
        )


class EstadoDisponible(EstadoAmbulancia):
    @property
    def nombre(self) -> EstadoAmbulanciaNombre:
        return EstadoAmbulanciaNombre.DISPONIBLE

    def permite_asignacion(self) -> bool:
        return True

    def asignar(self, ambulancia: "Ambulancia") -> None:
        ambulancia.cambiar_estado(EstadoEnCamino())

    def enviar_a_mantenimiento(self, ambulancia: "Ambulancia") -> None:
        ambulancia.cambiar_estado(EstadoEnMantenimiento())


class EstadoEnCamino(EstadoAmbulancia):
    @property
    def nombre(self) -> EstadoAmbulanciaNombre:
        return EstadoAmbulanciaNombre.EN_CAMINO

    def destino(self, emergencia, hospital):
        return emergencia.ubicacion if emergencia is not None else None

    def llegar_a_escena(self, ambulancia: "Ambulancia") -> None:
        ambulancia.cambiar_estado(EstadoEnEscena())


class EstadoEnEscena(EstadoAmbulancia):
    @property
    def nombre(self) -> EstadoAmbulanciaNombre:
        return EstadoAmbulanciaNombre.EN_ESCENA

    def espera_en_destino_s(self) -> int:
        return SEGUNDOS_ATENCION_EN_ESCENA

    def iniciar_traslado(self, ambulancia: "Ambulancia") -> None:
        ambulancia.cambiar_estado(EstadoTrasladando())

    def libera_cama_reservada(self) -> bool:
        return True

    def liberar(self, ambulancia, emergencia, ahora) -> None:
        # Atendido en sitio: la emergencia pasa por ATENDIDA y se cierra.
        emergencia.marcar_atendida()
        emergencia.cerrar(ahora)
        ambulancia.cambiar_estado(EstadoDisponible())


class EstadoTrasladando(EstadoAmbulancia):
    @property
    def nombre(self) -> EstadoAmbulanciaNombre:
        return EstadoAmbulanciaNombre.TRASLADANDO

    def destino(self, emergencia, hospital):
        return hospital.ubicacion if hospital is not None else None

    def llegar_a_hospital(self, ambulancia, emergencia, hospital) -> None:
        emergencia.marcar_atendida()
        if hospital is not None:  # sin destino definido la unidad no cambia de lugar
            ambulancia.ubicacion = hospital.ubicacion
        ambulancia.cambiar_estado(EstadoEnHospital())


class EstadoEnHospital(EstadoAmbulancia):
    @property
    def nombre(self) -> EstadoAmbulanciaNombre:
        return EstadoAmbulanciaNombre.EN_HOSPITAL

    def espera_en_destino_s(self) -> int:
        return SEGUNDOS_ENTREGA_EN_HOSPITAL

    def liberar(self, ambulancia, emergencia, ahora) -> None:
        emergencia.cerrar(ahora)
        ambulancia.cambiar_estado(EstadoDisponible())


class EstadoEnMantenimiento(EstadoAmbulancia):
    @property
    def nombre(self) -> EstadoAmbulanciaNombre:
        return EstadoAmbulanciaNombre.EN_MANTENIMIENTO

    def finalizar_mantenimiento(self, ambulancia: "Ambulancia") -> None:
        ambulancia.cambiar_estado(EstadoDisponible())


_ESTADOS: dict[EstadoAmbulanciaNombre, type[EstadoAmbulancia]] = {
    EstadoAmbulanciaNombre.DISPONIBLE: EstadoDisponible,
    EstadoAmbulanciaNombre.EN_CAMINO: EstadoEnCamino,
    EstadoAmbulanciaNombre.EN_ESCENA: EstadoEnEscena,
    EstadoAmbulanciaNombre.TRASLADANDO: EstadoTrasladando,
    EstadoAmbulanciaNombre.EN_HOSPITAL: EstadoEnHospital,
    EstadoAmbulanciaNombre.EN_MANTENIMIENTO: EstadoEnMantenimiento,
}


def estado_ambulancia_desde_nombre(nombre: EstadoAmbulanciaNombre) -> EstadoAmbulancia:
    """Reconstruye el estado desde su nombre (lo usará SQLite en la Fase 6), sin `if`."""
    return _ESTADOS[nombre]()
