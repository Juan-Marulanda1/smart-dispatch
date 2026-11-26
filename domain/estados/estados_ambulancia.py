from abc import ABC, abstractmethod
from enum import Enum
from typing import TYPE_CHECKING

from domain.errores import TransicionInvalidaError

if TYPE_CHECKING:
    from domain.entidades.ambulancia import Ambulancia


class EstadoAmbulanciaNombre(Enum):
    DISPONIBLE = "DISPONIBLE"
    EN_CAMINO = "EN_CAMINO"


class EstadoAmbulancia(ABC):
    """Patrón State: el estado actual decide qué transiciones son válidas.

    Problema que resuelve: evita `if estado == ...` repartidos por el código.
    La base rechaza todas las transiciones con TransicionInvalidaError; cada
    estado concreto sobrescribe solo las que sí permite (LSP: el contrato de la
    base ya dice que puede lanzar).
    """

    @property
    @abstractmethod
    def nombre(self) -> EstadoAmbulanciaNombre: ...

    def permite_asignacion(self) -> bool:
        return False

    def asignar(self, ambulancia: "Ambulancia") -> None:
        self._rechazar("asignar", ambulancia)

    def liberar(self, ambulancia: "Ambulancia") -> None:
        self._rechazar("liberar", ambulancia)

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


class EstadoEnCamino(EstadoAmbulancia):
    @property
    def nombre(self) -> EstadoAmbulanciaNombre:
        return EstadoAmbulanciaNombre.EN_CAMINO

    def liberar(self, ambulancia: "Ambulancia") -> None:
        ambulancia.cambiar_estado(EstadoDisponible())
