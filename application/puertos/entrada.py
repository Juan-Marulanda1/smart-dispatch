"""Puertos de entrada: lo único que conocen los adaptadores primarios (consola, API)."""
from abc import ABC, abstractmethod
from dataclasses import dataclass

from domain.triaje.reglas import ResultadoTriaje
from domain.value_objects import Especialidad, Gravedad, SignosVitales


@dataclass(frozen=True)
class RegistrarEmergenciaComando:
    paciente: str
    latitud: float
    longitud: float
    gravedad: Gravedad | None = None  # decisión manual; si falta se usan los signos
    signos_vitales: SignosVitales | None = None
    especialidad: Especialidad = Especialidad.GENERAL


@dataclass(frozen=True)
class ResultadoReasignacion:
    emergencia_id: str
    hospital_id: str | None  # None si sigue sin haber capacidad


@dataclass(frozen=True)
class HospitalDTO:
    id: str
    nombre: str
    latitud: float
    longitud: float
    especialidades: frozenset[Especialidad]
    camas_disponibles: int
    camas_uci_disponibles: int


@dataclass(frozen=True)
class ResultadoDespacho:
    emergencia_id: str
    estado: str  # valor de EstadoEmergenciaNombre
    ambulancia_id: str | None


@dataclass(frozen=True)
class PendienteDTO:
    emergencia_id: str
    paciente: str
    gravedad: Gravedad
    posicion: int
    minutos_espera: int


class RegistrarEmergenciaUseCase(ABC):
    @abstractmethod
    def ejecutar(self, comando: RegistrarEmergenciaComando) -> ResultadoDespacho: ...


class EvaluarTriajeUseCase(ABC):
    @abstractmethod
    def ejecutar(self, signos: SignosVitales) -> ResultadoTriaje:
        """Previsualiza el triaje sin registrar nada."""


class CancelarEmergenciaUseCase(ABC):
    @abstractmethod
    def cancelar_emergencia(self, emergencia_id: str) -> None: ...


class ProcesarColaUseCase(ABC):
    @abstractmethod
    def procesar_cola(self) -> list[ResultadoDespacho]:
        """Intenta asignar las pendientes en orden de prioridad."""


class ReasignarHospitalUseCase(ABC):
    @abstractmethod
    def reasignar_hospital(self, emergencia_id: str) -> ResultadoReasignacion:
        """Busca destino para una emergencia despachada que quedó sin hospital."""


class LiberarCamaUseCase(ABC):
    @abstractmethod
    def liberar_cama(self, hospital_id: str, requiere_uci: bool = False) -> None:
        """Alta de un paciente: devuelve una cama al hospital."""


class ListarHospitalesUseCase(ABC):
    @abstractmethod
    def listar_hospitales(self) -> list[HospitalDTO]: ...


class ListarPendientesUseCase(ABC):
    @abstractmethod
    def ejecutar(self) -> list[PendienteDTO]: ...


class CicloAmbulanciaUseCase(ABC):
    """Casos de uso del ciclo de vida de una ambulancia."""

    @abstractmethod
    def registrar_llegada_a_escena(self, ambulancia_id: str) -> None: ...

    @abstractmethod
    def iniciar_traslado(self, ambulancia_id: str) -> None: ...

    @abstractmethod
    def registrar_llegada_a_hospital(self, ambulancia_id: str) -> None: ...

    @abstractmethod
    def liberar(self, ambulancia_id: str) -> None: ...

    @abstractmethod
    def enviar_a_mantenimiento(self, ambulancia_id: str) -> None: ...

    @abstractmethod
    def finalizar_mantenimiento(self, ambulancia_id: str) -> None: ...
