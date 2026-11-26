from dataclasses import dataclass, field
from datetime import datetime

from domain.entidades.emergencia import Emergencia
from domain.entidades.hospital import Hospital
from domain.estados.estados_ambulancia import EstadoAmbulancia, EstadoDisponible
from domain.value_objects import TipoAmbulancia, Ubicacion


@dataclass
class Ambulancia:
    id: str
    tipo: TipoAmbulancia
    ubicacion: Ubicacion
    estado: EstadoAmbulancia = field(default_factory=EstadoDisponible)
    emergencia_asignada_id: str | None = None

    def cambiar_estado(self, nuevo_estado: EstadoAmbulancia) -> None:
        self.estado = nuevo_estado

    def esta_disponible(self) -> bool:
        return self.estado.permite_asignacion()

    def despachar(self, emergencia_id: str) -> None:
        self.estado.asignar(self)
        self.emergencia_asignada_id = emergencia_id

    def llegar_a_escena(self) -> None:
        self.estado.llegar_a_escena(self)

    def iniciar_traslado(self) -> None:
        self.estado.iniciar_traslado(self)

    def llegar_a_hospital(
        self, emergencia: Emergencia | None, hospital: Hospital | None = None
    ) -> None:
        self.estado.llegar_a_hospital(self, emergencia, hospital)

    def liberar(self, emergencia: Emergencia | None, ahora: datetime) -> None:
        self.estado.liberar(self, emergencia, ahora)
        self.emergencia_asignada_id = None

    def enviar_a_mantenimiento(self) -> None:
        self.estado.enviar_a_mantenimiento(self)

    def finalizar_mantenimiento(self) -> None:
        self.estado.finalizar_mantenimiento(self)
