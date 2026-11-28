"""Puertos de entrada: lo único que conocen los adaptadores primarios (consola, API)."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from domain.estados.estados_ambulancia import EstadoAmbulanciaNombre
from domain.estados.estados_emergencia import EstadoEmergenciaNombre
from domain.triaje.reglas import ResultadoTriaje
from domain.value_objects import (
    Especialidad,
    Gravedad,
    OrigenTriaje,
    SignosVitales,
    TipoAmbulancia,
)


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
    capacidad_camas: int
    capacidad_uci: int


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


@dataclass(frozen=True)
class EmergenciaDTO:
    id: str
    paciente: str
    latitud: float
    longitud: float
    gravedad: Gravedad
    estado: EstadoEmergenciaNombre
    ambulancia_id: str | None
    hospital_destino_id: str | None
    especialidad_requerida: Especialidad
    requiere_uci: bool
    motivo_triaje: str | None
    origen_triaje: OrigenTriaje | None
    recibida_en: datetime
    asignada_en: datetime | None
    cerrada_en: datetime | None


@dataclass(frozen=True)
class AmbulanciaDTO:
    id: str
    tipo: TipoAmbulancia
    latitud: float
    longitud: float
    estado: EstadoAmbulanciaNombre
    emergencia_asignada_id: str | None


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

    @abstractmethod
    def obtener_hospital(self, hospital_id: str) -> HospitalDTO: ...


class ConsultarEmergenciasUseCase(ABC):
    @abstractmethod
    def listar_emergencias(
        self, estado: EstadoEmergenciaNombre | None = None
    ) -> list[EmergenciaDTO]: ...

    @abstractmethod
    def obtener_emergencia(self, emergencia_id: str) -> EmergenciaDTO: ...


class ConsultarAmbulanciasUseCase(ABC):
    @abstractmethod
    def listar_ambulancias(
        self, estado: EstadoAmbulanciaNombre | None = None
    ) -> list[AmbulanciaDTO]: ...

    @abstractmethod
    def obtener_ambulancia(self, ambulancia_id: str) -> AmbulanciaDTO: ...


class ListarPendientesUseCase(ABC):
    @abstractmethod
    def ejecutar(self) -> list[PendienteDTO]: ...


@dataclass(frozen=True)
class EstadoSimulacionDTO:
    hora_simulada: datetime


class SimularTiempoUseCase(ABC):
    """Hace avanzar el tiempo simulado: mueve las ambulancias y encadena sus estados."""

    @abstractmethod
    def avanzar(self, segundos: float) -> EstadoSimulacionDTO: ...

    @abstractmethod
    def estado(self) -> EstadoSimulacionDTO: ...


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
