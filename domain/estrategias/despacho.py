from abc import ABC, abstractmethod

from domain.entidades.ambulancia import Ambulancia
from domain.entidades.emergencia import Emergencia
from domain.value_objects import TipoAmbulancia


class EstrategiaDespacho(ABC):
    """Strategy + Template Method.

    Problema que resuelve: cada gravedad prefiere un tipo de ambulancia distinto,
    pero el algoritmo de selección (filtrar por tipo, usar respaldo, elegir la
    más cercana) es el mismo. El esqueleto es fijo; las subclases solo declaran
    qué tipos prefieren y si aceptan otros como respaldo.
    """

    def seleccionar_unidad(
        self, emergencia: Emergencia, disponibles: list[Ambulancia]
    ) -> Ambulancia | None:
        candidatas = [a for a in disponibles if a.tipo in self.tipos_preferidos()]
        if not candidatas and self.acepta_respaldo():
            candidatas = [a for a in disponibles if a.tipo in self.tipos_respaldo()]
        return min(
            candidatas,
            key=lambda a: a.ubicacion.distancia_km(emergencia.ubicacion),
            default=None,
        )

    @abstractmethod
    def tipos_preferidos(self) -> set[TipoAmbulancia]: ...

    def tipos_respaldo(self) -> set[TipoAmbulancia]:
        return set(TipoAmbulancia)

    def acepta_respaldo(self) -> bool:
        return True


class EstrategiaCodigoRojo(EstrategiaDespacho):
    """Prioriza ambulancias MEDICALIZADAS."""

    def tipos_preferidos(self) -> set[TipoAmbulancia]:
        return {TipoAmbulancia.MEDICALIZADA}


class EstrategiaCodigoAmarillo(EstrategiaDespacho):
    """Prioriza ambulancias BASICAS para reservar las medicalizadas."""

    def tipos_preferidos(self) -> set[TipoAmbulancia]:
        return {TipoAmbulancia.BASICA}


class EstrategiaCodigoVerde(EstrategiaDespacho):
    """Solo BASICA y sin respaldo: nunca consume una medicalizada."""

    def tipos_preferidos(self) -> set[TipoAmbulancia]:
        return {TipoAmbulancia.BASICA}

    def acepta_respaldo(self) -> bool:
        return False


class EstrategiaCodigoNegro(EstrategiaDespacho):
    """Solo BASICA y sin respaldo; por Gravedad.prioridad queda al final de la cola."""

    def tipos_preferidos(self) -> set[TipoAmbulancia]:
        return {TipoAmbulancia.BASICA}

    def acepta_respaldo(self) -> bool:
        return False
