from abc import ABC, abstractmethod
from dataclasses import dataclass

from domain.errores import TriajeNoSoportadoError
from domain.value_objects import Gravedad, NivelConsciencia, SignosVitales

# Los umbrales son ILUSTRATIVOS y académicos (inspirados en START); no son criterio clínico.


@dataclass(frozen=True)
class ResultadoTriaje:
    gravedad: Gravedad
    regla_aplicada: str
    motivo: str


class ReglaTriaje(ABC):
    """Chain of Responsibility: cada regla decide si puede clasificar al paciente;
    si no, delega a la siguiente. Agregar una regla clínica no modifica las demás.

    Problema que resuelve: evitar un `if/elif` gigante de criterios clínicos cuyo
    orden importa; el orden vive en cómo se encadenan (ver bootstrap.py).
    """

    def __init__(self, siguiente: "ReglaTriaje | None" = None) -> None:
        self._siguiente = siguiente

    def evaluar(self, signos: SignosVitales) -> ResultadoTriaje:
        resultado = self._evaluar(signos)
        if resultado is not None:
            return resultado
        if self._siguiente is None:
            raise TriajeNoSoportadoError("Ninguna regla pudo clasificar al paciente.")
        return self._siguiente.evaluar(signos)

    @abstractmethod
    def _evaluar(self, signos: SignosVitales) -> ResultadoTriaje | None: ...

    def _clasificar(self, gravedad: Gravedad, motivo: str) -> ResultadoTriaje:
        return ResultadoTriaje(gravedad, type(self).__name__, motivo)


class ReglaSinSignosVitales(ReglaTriaje):
    def _evaluar(self, signos: SignosVitales) -> ResultadoTriaje | None:
        if not signos.respira and signos.frecuencia_cardiaca == 0:
            return self._clasificar(Gravedad.NEGRO, "No respira y sin pulso")
        return None


class ReglaInconsciencia(ReglaTriaje):
    def _evaluar(self, signos: SignosVitales) -> ResultadoTriaje | None:
        if signos.nivel_consciencia in (NivelConsciencia.DOLOR, NivelConsciencia.NO_RESPONDE):
            return self._clasificar(
                Gravedad.ROJO, f"Nivel de consciencia {signos.nivel_consciencia.value} (AVPU)"
            )
        return None


class ReglaSaturacionCritica(ReglaTriaje):
    def _evaluar(self, signos: SignosVitales) -> ResultadoTriaje | None:
        if signos.saturacion_o2 < 90:
            return self._clasificar(Gravedad.ROJO, f"SpO2 {signos.saturacion_o2}% < 90%")
        return None


class ReglaFrecuenciaCardiacaCritica(ReglaTriaje):
    def _evaluar(self, signos: SignosVitales) -> ResultadoTriaje | None:
        fc = signos.frecuencia_cardiaca
        if fc < 40 or fc > 140:
            return self._clasificar(Gravedad.ROJO, f"Frecuencia cardiaca crítica ({fc} lpm)")
        return None


class ReglaSangradoActivo(ReglaTriaje):
    def _evaluar(self, signos: SignosVitales) -> ResultadoTriaje | None:
        if signos.sangrado_activo:
            return self._clasificar(Gravedad.AMARILLO, "Sangrado activo")
        return None


class ReglaFrecuenciaCardiacaAlterada(ReglaTriaje):
    def _evaluar(self, signos: SignosVitales) -> ResultadoTriaje | None:
        fc = signos.frecuencia_cardiaca
        if 40 <= fc <= 50 or 120 <= fc <= 140:
            return self._clasificar(Gravedad.AMARILLO, f"Frecuencia cardiaca alterada ({fc} lpm)")
        return None


class ReglaNoDeambula(ReglaTriaje):
    def _evaluar(self, signos: SignosVitales) -> ResultadoTriaje | None:
        if not signos.puede_caminar:
            return self._clasificar(Gravedad.AMARILLO, "No puede caminar")
        return None


class ReglaPorDefecto(ReglaTriaje):
    """Final de la cadena: siempre responde."""

    def _evaluar(self, signos: SignosVitales) -> ResultadoTriaje | None:
        return self._clasificar(Gravedad.VERDE, "Sin criterios de mayor gravedad")
