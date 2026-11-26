from dataclasses import dataclass, field
from datetime import datetime

from domain.estados.estados_emergencia import EstadoEmergencia, EstadoRecibida
from domain.value_objects import Gravedad, OrigenTriaje, SignosVitales, Ubicacion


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

    def cambiar_estado(self, nuevo_estado: EstadoEmergencia) -> None:
        self.estado = nuevo_estado

    def poner_en_espera(self) -> None:
        self.estado.poner_en_espera(self)

    def asignar(self, ambulancia_id: str, ahora: datetime) -> None:
        self.estado.asignar(self)
        self.ambulancia_id = ambulancia_id
        self.asignada_en = ahora

    def marcar_atendida(self) -> None:
        self.estado.marcar_atendida(self)

    def cerrar(self, ahora: datetime) -> None:
        self.estado.cerrar(self)
        self.cerrada_en = ahora

    def cancelar(self) -> None:
        self.estado.cancelar(self)
