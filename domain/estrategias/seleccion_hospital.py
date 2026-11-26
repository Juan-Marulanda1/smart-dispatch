from abc import ABC, abstractmethod
from collections.abc import Callable

from domain.entidades.emergencia import Emergencia
from domain.entidades.hospital import Hospital


def filtrar_por_especialidad(
    emergencia: Emergencia,
    hospitales: list[Hospital],
    tiene_cama: Callable[[Hospital], bool],
) -> list[Hospital]:
    """Primero hospitales con la especialidad pedida y cama; si ninguno, cualquiera con cama."""
    con_cama = [h for h in hospitales if tiene_cama(h)]
    de_especialidad = [h for h in con_cama if emergencia.especialidad_requerida in h.especialidades]
    return de_especialidad or con_cama


def _mas_cercano(emergencia: Emergencia, candidatos: list[Hospital]) -> Hospital | None:
    return min(
        candidatos,
        key=lambda h: h.ubicacion.distancia_km(emergencia.ubicacion),
        default=None,
    )


class EstrategiaSeleccionHospital(ABC):
    """Strategy: cada gravedad decide cómo se elige el hospital de destino.

    Problema que resuelve: ROJO necesita UCI, AMARILLO/VERDE solo cama, y NEGRO no
    se traslada; sin esta interfaz el servicio tendría un if por gravedad.
    """

    @abstractmethod
    def seleccionar(self, emergencia: Emergencia, hospitales: list[Hospital]) -> Hospital | None: ...

    def requiere_destino(self) -> bool:
        """False solo para el Null Object: distingue "no aplica" de "no hay capacidad"."""
        return True


class HospitalMasCercanoConUCI(EstrategiaSeleccionHospital):
    def seleccionar(self, emergencia: Emergencia, hospitales: list[Hospital]) -> Hospital | None:
        candidatos = filtrar_por_especialidad(
            emergencia, hospitales, lambda h: h.tiene_cama(requiere_uci=True)
        )
        return _mas_cercano(emergencia, candidatos)


class HospitalMasCercanoConCama(EstrategiaSeleccionHospital):
    def seleccionar(self, emergencia: Emergencia, hospitales: list[Hospital]) -> Hospital | None:
        candidatos = filtrar_por_especialidad(
            emergencia, hospitales, lambda h: h.tiene_cama(requiere_uci=False)
        )
        return _mas_cercano(emergencia, candidatos)


class SinHospitalDestino(EstrategiaSeleccionHospital):
    """Null Object: devuelve None y el flujo continúa sin traslado.

    Problema que resuelve: el paciente NEGRO no se traslada. Con un objeto que
    "no hace nada" el servicio trata a todas las gravedades igual; la alternativa
    `if gravedad == NEGRO` obligaría a tocar el servicio cada vez que cambie la
    regla de quién se traslada.
    """

    def seleccionar(self, emergencia: Emergencia, hospitales: list[Hospital]) -> Hospital | None:
        return None

    def requiere_destino(self) -> bool:
        return False
