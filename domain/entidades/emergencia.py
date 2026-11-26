from dataclasses import dataclass
from datetime import datetime

from domain.value_objects import Gravedad, Ubicacion


@dataclass
class Emergencia:
    id: str
    paciente: str
    ubicacion: Ubicacion
    gravedad: Gravedad
    recibida_en: datetime
    ambulancia_id: str | None = None
