from dataclasses import dataclass, field
from domain.states import EstadoAmbulancia, EstadoDisponible

@dataclass
class Emergencia:
    id: str
    paciente: str
    gravedad: str  # "ROJO" (crítico) o "AMARILLO" (moderado)
    distancia_km: float


@dataclass
class Ambulancia:
    id: str
    tipo: str  # "MEDICALIZADA" o "BASICA"
    distancia_base_km: float
    estado: EstadoAmbulancia = field(default_factory=EstadoDisponible)

    def cambiar_estado(self, nuevo_estado: EstadoAmbulancia) -> None:
        self.estado = nuevo_estado

    def esta_disponible(self) -> bool:
        return self.estado.nombre() == "DISPONIBLE"

    def despachar(self) -> None:
        self.estado.asignar(self)

    def finalizar_servicio(self) -> None:
        self.estado.liberar(self)
