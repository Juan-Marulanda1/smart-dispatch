from dataclasses import dataclass
from enum import Enum
from math import asin, cos, radians, sin, sqrt

from domain.errores import DatosInvalidosError

RADIO_TIERRA_KM = 6371.0


class Gravedad(Enum):
    ROJO = 1  # el valor es la prioridad: menor = más urgente
    AMARILLO = 2
    VERDE = 3  # se usa en la Fase 4
    NEGRO = 4  # se usa en la Fase 4

    @property
    def prioridad(self) -> int:
        return self.value


class TipoAmbulancia(Enum):
    BASICA = "BASICA"
    MEDICALIZADA = "MEDICALIZADA"


@dataclass(frozen=True)
class Ubicacion:
    latitud: float
    longitud: float

    def __post_init__(self) -> None:
        if not -90 <= self.latitud <= 90:
            raise DatosInvalidosError(f"Latitud fuera de rango: {self.latitud}")
        if not -180 <= self.longitud <= 180:
            raise DatosInvalidosError(f"Longitud fuera de rango: {self.longitud}")

    def distancia_km(self, otra: "Ubicacion") -> float:
        """Distancia de círculo máximo (Haversine) en kilómetros."""
        fi1, fi2 = radians(self.latitud), radians(otra.latitud)
        d_fi = fi2 - fi1
        d_lambda = radians(otra.longitud - self.longitud)
        a = sin(d_fi / 2) ** 2 + cos(fi1) * cos(fi2) * sin(d_lambda / 2) ** 2
        return 2 * RADIO_TIERRA_KM * asin(sqrt(a))
