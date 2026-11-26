"""Texto legible de cada evento. Diccionario {TipoEvento: formateador}, sin isinstance."""
from collections.abc import Callable

from domain.eventos import (
    AmbulanciaDespachada,
    AmbulanciaLiberada,
    EmergenciaCancelada,
    EmergenciaCerrada,
    EstadoAmbulanciaCambiado,
    EventoDominio,
    SinUnidadesDisponibles,
)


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


def _estado_cambiado(e: EstadoAmbulanciaCambiado) -> str:
    return (
        f"[ESTADO] Unidad {e.ambulancia_id}: "
        f"{e.estado_anterior.value} -> {e.estado_nuevo.value}."
    )


def _cerrada(e: EmergenciaCerrada) -> str:
    return f"[CIERRE] Emergencia {e.emergencia_id} cerrada (unidad {e.ambulancia_id})."


def _cancelada(e: EmergenciaCancelada) -> str:
    return f"[CANCELADA] Emergencia {e.emergencia_id} de {e.paciente} cancelada."


FORMATEADORES: dict[type[EventoDominio], Callable[..., str]] = {
    AmbulanciaDespachada: _despachada,
    AmbulanciaLiberada: _liberada,
    SinUnidadesDisponibles: _sin_unidades,
    EstadoAmbulanciaCambiado: _estado_cambiado,
    EmergenciaCerrada: _cerrada,
    EmergenciaCancelada: _cancelada,
}
