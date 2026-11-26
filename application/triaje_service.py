from dataclasses import dataclass

from application.puertos.entrada import EvaluarTriajeUseCase
from domain.errores import DatosInvalidosError
from domain.triaje.reglas import ReglaTriaje, ResultadoTriaje
from domain.value_objects import Gravedad, OrigenTriaje, SignosVitales

REGLA_MANUAL = "TriajeManual"


@dataclass(frozen=True)
class ClasificacionTriaje:
    resultado: ResultadoTriaje
    origen: OrigenTriaje


class TriajeService(EvaluarTriajeUseCase):
    """Clasifica por la cadena de reglas o respeta la gravedad manual del operador."""

    def __init__(self, cadena: ReglaTriaje) -> None:
        self._cadena = cadena

    def ejecutar(self, signos: SignosVitales) -> ResultadoTriaje:
        """Previsualiza el triaje sin registrar nada."""
        return self._cadena.evaluar(signos)

    def clasificar(
        self, gravedad: Gravedad | None, signos: SignosVitales | None
    ) -> ClasificacionTriaje:
        if gravedad is not None:  # decisión manual: tiene prioridad sobre la cadena
            manual = ResultadoTriaje(gravedad, REGLA_MANUAL, "Decisión manual del operador")
            return ClasificacionTriaje(manual, OrigenTriaje.MANUAL)
        if signos is None:
            raise DatosInvalidosError("Debe indicar la gravedad o los signos vitales.")
        return ClasificacionTriaje(self.ejecutar(signos), OrigenTriaje.AUTOMATICO)
