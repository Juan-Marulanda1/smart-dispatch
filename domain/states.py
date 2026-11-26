from abc import ABC, abstractmethod

class EstadoAmbulancia(ABC):
    """Patrón State: Define qué operaciones son válidas según el estado actual de la ambulancia."""
    @abstractmethod
    def asignar(self, ambulancia) -> None:
        pass

    @abstractmethod
    def liberar(self, ambulancia) -> None:
        pass

    @abstractmethod
    def nombre(self) -> str:
        pass


class EstadoDisponible(EstadoAmbulancia):
    def asignar(self, ambulancia) -> None:
        ambulancia.cambiar_estado(EstadoEnCamino())

    def liberar(self, ambulancia) -> None:
        raise ValueError(f"La ambulancia {ambulancia.id} ya está disponible.")

    def nombre(self) -> str:
        return "DISPONIBLE"


class EstadoEnCamino(EstadoAmbulancia):
    def asignar(self, ambulancia) -> None:
        raise ValueError(f"La ambulancia {ambulancia.id} ya está atendiendo una emergencia.")

    def liberar(self, ambulancia) -> None:
        ambulancia.cambiar_estado(EstadoDisponible())

    def nombre(self) -> str:
        return "EN_CAMINO"
