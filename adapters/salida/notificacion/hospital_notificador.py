from collections.abc import Callable

from domain.eventos import (
    AmbulanciaDespachada,
    AmbulanciaLiberada,
    EventoDominio,
    SinUnidadesDisponibles,
)
from domain.puertos.salida import ObservadorEventosPort


def _despachada(e: AmbulanciaDespachada) -> str:
    return (
        f"[DESPACHO] Emergencia {e.emergencia_id} (Triaje {e.gravedad.name}) -> "
        f"Unidad {e.ambulancia_id} ({e.tipo_ambulancia.value}) asignada a {e.paciente}."
    )


def _liberada(e: AmbulanciaLiberada) -> str:
    return f"[LIBERADA] Unidad {e.ambulancia_id} vuelve a estar DISPONIBLE."


def _sin_unidades(e: SinUnidadesDisponibles) -> str:
    return (
        f"[ALERTA] Sin unidades disponibles para emergencia {e.emergencia_id} "
        f"({e.paciente}, {e.gravedad.name})."
    )


_FORMATEADORES: dict[type[EventoDominio], Callable[..., str]] = {
    AmbulanciaDespachada: _despachada,
    AmbulanciaLiberada: _liberada,
    SinUnidadesDisponibles: _sin_unidades,
}


class HospitalNotificadorAdapter(ObservadorEventosPort):
    """Notifica a la sala de urgencias. Eventos sin formateador se ignoran."""

    def manejar(self, evento: EventoDominio) -> None:
        formateador = _FORMATEADORES.get(type(evento))
        if formateador is not None:
            print(f"🏥 [HOSPITAL RECEPTOR] {formateador(evento)}")
