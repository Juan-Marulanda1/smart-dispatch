from domain.errores import TriajeNoSoportadoError
from domain.estrategias.despacho import EstrategiaDespacho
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
