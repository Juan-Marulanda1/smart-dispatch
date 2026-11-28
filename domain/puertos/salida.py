from abc import ABC, abstractmethod
from datetime import datetime

from domain.entidades.ambulancia import Ambulancia
from domain.entidades.emergencia import Emergencia
from domain.entidades.hospital import Hospital
from domain.eventos import EventoDominio


class RepositorioAmbulanciasPort(ABC):
    """Puerto de salida: persistencia de ambulancias (antes RepositorioFlotaPort)."""

    @abstractmethod
    def obtener(self, id: str) -> Ambulancia:
        """Lanza RecursoNoEncontradoError si no existe."""

    @abstractmethod
    def listar(self) -> list[Ambulancia]: ...

    @abstractmethod
    def listar_disponibles(self) -> list[Ambulancia]: ...

    @abstractmethod
    def guardar(self, ambulancia: Ambulancia) -> None: ...


class RepositorioEmergenciasPort(ABC):
    """Puerto de salida: persistencia de emergencias."""

    @abstractmethod
    def obtener(self, id: str) -> Emergencia:
        """Lanza RecursoNoEncontradoError si no existe."""

    @abstractmethod
    def listar(self) -> list[Emergencia]: ...

    @abstractmethod
    def listar_en_espera(self) -> list[Emergencia]:
        """Emergencias en estado EN_ESPERA (la cola), sin ordenar."""

    @abstractmethod
    def guardar(self, emergencia: Emergencia) -> None: ...

    @abstractmethod
    def siguiente_id(self) -> str:
        """Genera el siguiente identificador: EMG-0001, EMG-0002, ..."""


class ObservadorEventosPort(ABC):
    """Observer + puerto de salida: recibe eventos de dominio tipados."""

    @abstractmethod
    def manejar(self, evento: EventoDominio) -> None: ...


class RelojPort(ABC):
    """Puerto de salida: única fuente de la hora actual."""

    @abstractmethod
    def ahora(self) -> datetime: ...


class RelojAvanzablePort(RelojPort):
    """Reloj de simulación: además de dar la hora, permite hacerla avanzar a voluntad."""

    @abstractmethod
    def avanzar(self, segundos: float) -> None: ...


class RepositorioHospitalesPort(ABC):
    """Puerto de salida: persistencia de hospitales."""

    @abstractmethod
    def obtener(self, id: str) -> Hospital:
        """Lanza RecursoNoEncontradoError si no existe."""

    @abstractmethod
    def listar(self) -> list[Hospital]: ...

    @abstractmethod
    def guardar(self, hospital: Hospital) -> None: ...


class UnidadDeTrabajoPort(ABC):
    """Puerto de salida: agrupa varias escrituras en una operación atómica.

    Se usa como context manager: `with uow:`. Si el bloque termina con excepción
    se deshace todo; si no, se confirma. Es re-entrante: solo el bloque más
    externo confirma o deshace.
    """

    @abstractmethod
    def __enter__(self) -> "UnidadDeTrabajoPort": ...

    @abstractmethod
    def __exit__(self, tipo_exc, valor_exc, traza) -> None: ...
