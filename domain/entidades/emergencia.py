from dataclasses import dataclass, field
from datetime import datetime

from domain.errores import TransicionInvalidaError
from domain.estados.estados_emergencia import EstadoEmergencia, EstadoRecibida
from domain.value_objects import (
    Especialidad,
    Gravedad,
    OrigenTriaje,
    SignosVitales,
    Ubicacion,
)


@dataclass
class Emergencia:
    id: str
    paciente: str
    ubicacion: Ubicacion
    gravedad: Gravedad
    recibida_en: datetime
    ambulancia_id: str | None = None
    estado: EstadoEmergencia = field(default_factory=EstadoRecibida)
    asignada_en: datetime | None = None
    cerrada_en: datetime | None = None
    signos_vitales: SignosVitales | None = None
    motivo_triaje: str | None = None
    origen_triaje: OrigenTriaje | None = None
    especialidad_requerida: Especialidad = Especialidad.GENERAL
    hospital_destino_id: str | None = None
    requiere_uci: bool = False

    def cambiar_estado(self, nuevo_estado: EstadoEmergencia) -> None:
        self.estado = nuevo_estado

    def poner_en_espera(self) -> None:
        self.estado.poner_en_espera(self)

    def asignar(self, ambulancia_id: str, ahora: datetime) -> None:
        self.estado.asignar(self)
        self.ambulancia_id = ambulancia_id
        self.asignada_en = ahora

    def asignar_hospital(self, hospital_id: str) -> None:
        if not self.estado.permite_asignar_hospital():
            raise TransicionInvalidaError(
                f"No se puede asignar hospital: {self.id} está {self.estado.nombre.value}"
            )
        if self.hospital_destino_id is not None:
            raise TransicionInvalidaError(
                f"{self.id} ya tiene hospital asignado ({self.hospital_destino_id})"
            )
        self.hospital_destino_id = hospital_id

    def marcar_atendida(self) -> None:
        self.estado.marcar_atendida(self)

    def cerrar(self, ahora: datetime) -> None:
        self.estado.cerrar(self)
        self.cerrada_en = ahora

    def cancelar(self) -> None:
        self.estado.cancelar(self)
