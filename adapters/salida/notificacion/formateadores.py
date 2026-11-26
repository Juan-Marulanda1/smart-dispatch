"""Texto legible de cada evento. Diccionario {TipoEvento: formateador}, sin isinstance."""
from collections.abc import Callable

from domain.eventos import (
    AmbulanciaDespachada,
    AmbulanciaLiberada,
    EmergenciaCancelada,
    EmergenciaAsignadaDesdeCola,
    EmergenciaCerrada,
    EmergenciaEnEspera,
    EstadoAmbulanciaCambiado,
    EventoDominio,
    HospitalAsignado,
    SinCapacidadHospitalaria,
    TriajeRealizado,
)


def _despachada(e: AmbulanciaDespachada) -> str:
    return (
        f"[DESPACHO] Emergencia {e.emergencia_id} (Triaje {e.gravedad.name}) -> "
        f"Unidad {e.ambulancia_id} ({e.tipo_ambulancia.value}) asignada a {e.paciente}."
    )


def _liberada(e: AmbulanciaLiberada) -> str:
    return f"[LIBERADA] Unidad {e.ambulancia_id} vuelve a estar DISPONIBLE."


def _en_espera(e: EmergenciaEnEspera) -> str:
    return (
        f"[ALERTA] Sin unidades disponibles: emergencia {e.emergencia_id} "
        f"({e.paciente}, {e.gravedad.name}) en espera, posición {e.posicion_en_cola}."
    )


def _desde_cola(e: EmergenciaAsignadaDesdeCola) -> str:
    return (
        f"[COLA] Emergencia {e.emergencia_id} ({e.gravedad.name}) sale de la cola -> "
        f"Unidad {e.ambulancia_id} ({e.tipo_ambulancia.value}) asignada a {e.paciente}."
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


def _triaje(e: TriajeRealizado) -> str:
    return (
        f"[TRIAJE] {e.emergencia_id}: {e.gravedad.name} ({e.origen.value}, "
        f"{e.regla_aplicada}): {e.motivo}."
    )


def _hospital(e: HospitalAsignado) -> str:
    cama = "UCI" if e.requiere_uci else "cama"
    return f"[HOSPITAL] {e.emergencia_id} -> {e.hospital_nombre} ({cama} reservada)."


def _sin_capacidad(e: SinCapacidadHospitalaria) -> str:
    return (
        f"[ALERTA] Sin capacidad hospitalaria para {e.emergencia_id} "
        f"({e.especialidad.name}); destino por definir."
    )


FORMATEADORES: dict[type[EventoDominio], Callable[..., str]] = {
    AmbulanciaDespachada: _despachada,
    AmbulanciaLiberada: _liberada,
    EmergenciaEnEspera: _en_espera,
    EmergenciaAsignadaDesdeCola: _desde_cola,
    EstadoAmbulanciaCambiado: _estado_cambiado,
    EmergenciaCerrada: _cerrada,
    EmergenciaCancelada: _cancelada,
    TriajeRealizado: _triaje,
    HospitalAsignado: _hospital,
    SinCapacidadHospitalaria: _sin_capacidad,
}
