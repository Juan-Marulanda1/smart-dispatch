from dataclasses import dataclass

from domain.errores import TransicionInvalidaError
from domain.value_objects import Especialidad, Ubicacion


@dataclass
class Hospital:
    id: str
    nombre: str
    ubicacion: Ubicacion
    especialidades: frozenset[Especialidad]
    camas_disponibles: int
    camas_uci_disponibles: int
    # Capacidad total: permite validar que un alta no "cree" camas. Si no se indica,
    # se toma la disponibilidad inicial.
    capacidad_camas: int | None = None
    capacidad_uci: int | None = None

    def __post_init__(self) -> None:
        if self.capacidad_camas is None:
            self.capacidad_camas = self.camas_disponibles
        if self.capacidad_uci is None:
            self.capacidad_uci = self.camas_uci_disponibles

    def tiene_cama(self, requiere_uci: bool) -> bool:
        return (self.camas_uci_disponibles if requiere_uci else self.camas_disponibles) > 0

    def reservar_cama(self, requiere_uci: bool) -> None:
        if not self.tiene_cama(requiere_uci):
            tipo = "UCI" if requiere_uci else "general"
            raise TransicionInvalidaError(f"{self.nombre} no tiene camas {tipo} disponibles.")
        if requiere_uci:
            self.camas_uci_disponibles -= 1
        else:
            self.camas_disponibles -= 1

    def liberar_cama(self, requiere_uci: bool) -> None:
        if requiere_uci:
            if self.camas_uci_disponibles >= self.capacidad_uci:
                raise TransicionInvalidaError(f"{self.nombre} no tiene camas UCI ocupadas.")
            self.camas_uci_disponibles += 1
        else:
            if self.camas_disponibles >= self.capacidad_camas:
                raise TransicionInvalidaError(f"{self.nombre} no tiene camas generales ocupadas.")
            self.camas_disponibles += 1
