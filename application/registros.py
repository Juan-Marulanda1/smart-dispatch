from domain.errores import TriajeNoSoportadoError
from domain.estrategias.despacho import EstrategiaDespacho
from domain.estrategias.seleccion_hospital import EstrategiaSeleccionHospital
from domain.value_objects import Gravedad


class RegistroEstrategiasDespacho:
    """Registry/Factory de estrategias.

    Problema que resuelve: el servicio no debe conocer las clases concretas ni
    elegir con if/elif. Agregar una gravedad = una clase nueva + una línea en
    bootstrap.py, sin tocar el servicio (OCP).
    """

    def __init__(self) -> None:
        self._estrategias: dict[Gravedad, EstrategiaDespacho] = {}

    def registrar(self, gravedad: Gravedad, estrategia: EstrategiaDespacho) -> None:
        self._estrategias[gravedad] = estrategia

    def obtener(self, gravedad: Gravedad) -> EstrategiaDespacho:
        try:
            return self._estrategias[gravedad]
        except KeyError:
            raise TriajeNoSoportadoError(
                f"Nivel de triaje no soportado: {gravedad.name}"
            ) from None


class RegistroEstrategiasHospital:
    """Registry de estrategias de selección de hospital, indexado por gravedad.

    Mismo problema que RegistroEstrategiasDespacho: el servicio no conoce clases
    concretas; todo se cablea en bootstrap.py.
    """

    def __init__(self) -> None:
        self._estrategias: dict[Gravedad, EstrategiaSeleccionHospital] = {}

    def registrar(self, gravedad: Gravedad, estrategia: EstrategiaSeleccionHospital) -> None:
        self._estrategias[gravedad] = estrategia

    def obtener(self, gravedad: Gravedad) -> EstrategiaSeleccionHospital:
        try:
            return self._estrategias[gravedad]
        except KeyError:
            raise TriajeNoSoportadoError(
                f"Sin estrategia de hospital para la gravedad: {gravedad.name}"
            ) from None
