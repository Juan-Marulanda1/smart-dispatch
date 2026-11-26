from abc import ABC, abstractmethod
from typing import List, Optional
from domain.entities import Ambulancia, Emergencia

class EstrategiaDespacho(ABC):
    """Patrón Strategy: Interfaz para seleccionar la mejor ambulancia."""
    @abstractmethod
    def seleccionar_unidad(self, emergencia: Emergencia, flota: List[Ambulancia]) -> Optional[Ambulancia]:
        pass


class EstrategiaCodigoRojo(EstrategiaDespacho):
    """Prioriza ambulancia MEDICALIZADA disponible más cercana."""
    def seleccionar_unidad(self, emergencia: Emergencia, flota: List[Ambulancia]) -> Optional[Ambulancia]:
        disponibles = [a for a in flota if a.esta_disponible() and a.tipo == "MEDICALIZADA"]
        if not disponibles:
            disponibles = [a for a in flota if a.esta_disponible()]
        if not disponibles:
            return None
        return min(disponibles, key=lambda a: abs(a.distancia_base_km - emergencia.distancia_km))


class EstrategiaCodigoAmarillo(EstrategiaDespacho):
    """Prioriza ambulancia BASICA disponible para reservar las medicalizadas."""
    def seleccionar_unidad(self, emergencia: Emergencia, flota: List[Ambulancia]) -> Optional[Ambulancia]:
        disponibles = [a for a in flota if a.esta_disponible() and a.tipo == "BASICA"]
        if not disponibles:
            disponibles = [a for a in flota if a.esta_disponible()]
        if not disponibles:
            return None
        return min(disponibles, key=lambda a: abs(a.distancia_base_km - emergencia.distancia_km))
