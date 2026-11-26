"""Puertos de entrada: lo único que conocen los adaptadores primarios (consola, API)."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

from domain.value_objects import Gravedad


@dataclass(frozen=True)
class RegistrarEmergenciaComando:
    paciente: str
    latitud: float
    longitud: float
    gravedad: Gravedad  # en la Fase 4 pasa a ser opcional (Gravedad | None)


class EstadoResultado(Enum):
    """Resultado del despacho. La Fase 2/3 lo reemplaza por el estado real de la emergencia."""

    ASIGNADA = "ASIGNADA"
    SIN_UNIDADES = "SIN_UNIDADES"


@dataclass(frozen=True)
class ResultadoDespacho:
    emergencia_id: str
    estado: str  # valor de EstadoResultado
    ambulancia_id: str | None


class RegistrarEmergenciaUseCase(ABC):
    @abstractmethod
    def ejecutar(self, comando: RegistrarEmergenciaComando) -> ResultadoDespacho: ...


class LiberarAmbulanciaUseCase(ABC):
    @abstractmethod
    def ejecutar(self, ambulancia_id: str) -> None: ...
