from abc import ABC, abstractmethod
from enum import Enum
from typing import TYPE_CHECKING

from domain.errores import TransicionInvalidaError

if TYPE_CHECKING:
    from domain.entidades.emergencia import Emergencia


class EstadoEmergenciaNombre(Enum):
    RECIBIDA = "RECIBIDA"
    EN_ESPERA = "EN_ESPERA"
    ASIGNADA = "ASIGNADA"
    ATENDIDA = "ATENDIDA"
    CERRADA = "CERRADA"
    CANCELADA = "CANCELADA"


class EstadoEmergencia(ABC):
    """Patrón State para el ciclo de vida de la emergencia.

    Problema que resuelve: impedir transiciones absurdas (cerrar una emergencia
    que nunca se atendió, cancelar una ya asignada) sin `if` en los servicios.
    Misma mecánica que EstadoAmbulancia: la base rechaza todo y cada estado
    concreto habilita solo lo suyo.
    """

    @property
    @abstractmethod
    def nombre(self) -> EstadoEmergenciaNombre: ...

    def permite_asignar_hospital(self) -> bool:
        return False

    def poner_en_espera(self, emergencia: "Emergencia") -> None:
        self._rechazar("poner en espera", emergencia)

    def asignar(self, emergencia: "Emergencia") -> None:
        self._rechazar("asignar", emergencia)

    def marcar_atendida(self, emergencia: "Emergencia") -> None:
        self._rechazar("marcar como atendida", emergencia)

    def cerrar(self, emergencia: "Emergencia") -> None:
        self._rechazar("cerrar", emergencia)

    def cancelar(self, emergencia: "Emergencia") -> None:
        self._rechazar("cancelar", emergencia)

    def _rechazar(self, accion: str, emergencia: "Emergencia") -> None:
        raise TransicionInvalidaError(
            f"No se puede {accion}: {emergencia.id} está {self.nombre.value}"
        )


class EstadoRecibida(EstadoEmergencia):
    @property
    def nombre(self) -> EstadoEmergenciaNombre:
        return EstadoEmergenciaNombre.RECIBIDA

    def poner_en_espera(self, emergencia: "Emergencia") -> None:
        emergencia.cambiar_estado(EstadoEnEspera())

    def asignar(self, emergencia: "Emergencia") -> None:
        emergencia.cambiar_estado(EstadoAsignada())

    def cancelar(self, emergencia: "Emergencia") -> None:
        emergencia.cambiar_estado(EstadoCancelada())


class EstadoEnEspera(EstadoEmergencia):
    @property
    def nombre(self) -> EstadoEmergenciaNombre:
        return EstadoEmergenciaNombre.EN_ESPERA

    def asignar(self, emergencia: "Emergencia") -> None:
        emergencia.cambiar_estado(EstadoAsignada())

    def cancelar(self, emergencia: "Emergencia") -> None:
        emergencia.cambiar_estado(EstadoCancelada())


class EstadoAsignada(EstadoEmergencia):
    @property
    def nombre(self) -> EstadoEmergenciaNombre:
        return EstadoEmergenciaNombre.ASIGNADA

    def permite_asignar_hospital(self) -> bool:
        return True

    def marcar_atendida(self, emergencia: "Emergencia") -> None:
        emergencia.cambiar_estado(EstadoAtendida())


class EstadoAtendida(EstadoEmergencia):
    @property
    def nombre(self) -> EstadoEmergenciaNombre:
        return EstadoEmergenciaNombre.ATENDIDA

    def cerrar(self, emergencia: "Emergencia") -> None:
        emergencia.cambiar_estado(EstadoCerrada())


class EstadoCerrada(EstadoEmergencia):
    @property
    def nombre(self) -> EstadoEmergenciaNombre:
        return EstadoEmergenciaNombre.CERRADA


class EstadoCancelada(EstadoEmergencia):
    @property
    def nombre(self) -> EstadoEmergenciaNombre:
        return EstadoEmergenciaNombre.CANCELADA


_ESTADOS: dict[EstadoEmergenciaNombre, type[EstadoEmergencia]] = {
    EstadoEmergenciaNombre.RECIBIDA: EstadoRecibida,
    EstadoEmergenciaNombre.EN_ESPERA: EstadoEnEspera,
    EstadoEmergenciaNombre.ASIGNADA: EstadoAsignada,
    EstadoEmergenciaNombre.ATENDIDA: EstadoAtendida,
    EstadoEmergenciaNombre.CERRADA: EstadoCerrada,
    EstadoEmergenciaNombre.CANCELADA: EstadoCancelada,
}


def estado_emergencia_desde_nombre(nombre: EstadoEmergenciaNombre) -> EstadoEmergencia:
    """Reconstruye el estado desde su nombre (lo usará SQLite en la Fase 6), sin `if`."""
    return _ESTADOS[nombre]()
