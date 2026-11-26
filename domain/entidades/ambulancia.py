from dataclasses import dataclass, field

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

    def finalizar_servicio(self) -> None:
        self.estado.liberar(self)
        self.emergencia_asignada_id = None
