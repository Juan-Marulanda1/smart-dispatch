from abc import ABC, abstractmethod
from typing import List
from domain.entities import Ambulancia

class RepositorioFlotaPort(ABC):
    """Puerto de Salida (Hexagonal): Contrato para persistencia de ambulancias."""
    @abstractmethod
    def obtener_todas(self) -> List[Ambulancia]:
        pass

    @abstractmethod
    def guardar(self, ambulancia: Ambulancia) -> None:
        pass


class ObservadorEmergenciaPort(ABC):
    """Patrón Observer + Puerto de Salida: Notificación de eventos de despacho."""
    @abstractmethod
    def notificar(self, mensaje: str) -> None:
        pass
