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

    @property
    def requiere_uci(self) -> bool:
        return self in _GRAVEDADES_CON_UCI


_GRAVEDADES_CON_UCI = frozenset({Gravedad.ROJO})


class Especialidad(Enum):
    GENERAL = "GENERAL"
    TRAUMA = "TRAUMA"
    CARDIOLOGIA = "CARDIOLOGIA"
    PEDIATRIA = "PEDIATRIA"
    NEUROLOGIA = "NEUROLOGIA"
    QUEMADOS = "QUEMADOS"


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

    def mover_hacia(self, destino: "Ubicacion", distancia_km: float) -> "Ubicacion":
        """Avanza en línea recta hasta `distancia_km`; si alcanza el destino, devuelve el destino.
        Interpolación lineal de coordenadas (válida para las distancias urbanas del sistema)."""
        total = self.distancia_km(destino)
        if distancia_km >= total:
            return destino
        fraccion = distancia_km / total
        return Ubicacion(
            self.latitud + (destino.latitud - self.latitud) * fraccion,
            self.longitud + (destino.longitud - self.longitud) * fraccion,
        )


class NivelConsciencia(Enum):
    """Escala AVPU."""

    ALERTA = "A"
    VERBAL = "V"
    DOLOR = "P"
    NO_RESPONDE = "U"


class OrigenTriaje(Enum):
    MANUAL = "MANUAL"
    AUTOMATICO = "AUTOMATICO"


@dataclass(frozen=True)
class SignosVitales:
    respira: bool
    frecuencia_cardiaca: int  # lpm
    saturacion_o2: int  # %
    nivel_consciencia: NivelConsciencia
    sangrado_activo: bool = False
    puede_caminar: bool = True

    def __post_init__(self) -> None:
        if not 0 <= self.frecuencia_cardiaca <= 300:
            raise DatosInvalidosError(
                f"Frecuencia cardiaca fuera de rango (0..300): {self.frecuencia_cardiaca}"
            )
        if not 0 <= self.saturacion_o2 <= 100:
            raise DatosInvalidosError(
                f"Saturación de O2 fuera de rango (0..100): {self.saturacion_o2}"
            )
