from datetime import datetime

from domain.entidades.emergencia import Emergencia
from domain.estrategias.despacho import EstrategiaDespacho
from domain.eventos import EventoDominio
from domain.puertos.salida import ObservadorEventosPort, RelojPort
from domain.value_objects import Gravedad, TipoAmbulancia, Ubicacion

CENTRO = Ubicacion(4.8133, -75.6961)


class RelojFijo(RelojPort):
    def __init__(self, instante: datetime | None = None) -> None:
        self.instante = instante or datetime(2026, 1, 1, 12, 0, 0)

    def ahora(self) -> datetime:
        return self.instante


class ObservadorEspia(ObservadorEventosPort):
    def __init__(self) -> None:
        self.eventos: list[EventoDominio] = []

    def manejar(self, evento: EventoDominio) -> None:
        self.eventos.append(evento)


class ObservadorQueFalla(ObservadorEventosPort):
    def manejar(self, evento: EventoDominio) -> None:
        raise ValueError("fallo simulado")


class EstrategiaSoloMedicalizada(EstrategiaDespacho):
    """Doble de prueba: exige MEDICALIZADA y no acepta respaldo (como hará VERDE con BASICA)."""

    def tipos_preferidos(self) -> set[TipoAmbulancia]:
        return {TipoAmbulancia.MEDICALIZADA}

    def acepta_respaldo(self) -> bool:
        return False


def hacer_emergencia(gravedad: Gravedad = Gravedad.ROJO, ubicacion: Ubicacion = CENTRO) -> Emergencia:
    return Emergencia("EMG-0001", "Paciente", ubicacion, gravedad, datetime(2026, 1, 1))
