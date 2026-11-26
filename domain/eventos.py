"""Eventos de dominio: llevan datos (ids, gravedad, tipo), nunca mensajes de texto.
El texto lo arma cada adaptador que los consume."""
from dataclasses import dataclass
from datetime import datetime

from domain.estados.estados_ambulancia import EstadoAmbulanciaNombre
from domain.value_objects import Gravedad, OrigenTriaje, TipoAmbulancia


@dataclass(frozen=True, kw_only=True)
class EventoDominio:
    ocurrido_en: datetime


@dataclass(frozen=True, kw_only=True)
class AmbulanciaDespachada(EventoDominio):
    emergencia_id: str
    ambulancia_id: str
    paciente: str
    gravedad: Gravedad
    tipo_ambulancia: TipoAmbulancia


@dataclass(frozen=True, kw_only=True)
class AmbulanciaLiberada(EventoDominio):
    ambulancia_id: str


@dataclass(frozen=True, kw_only=True)
class EmergenciaEnEspera(EventoDominio):
    emergencia_id: str
    paciente: str
    gravedad: Gravedad
    posicion_en_cola: int


@dataclass(frozen=True, kw_only=True)
class EmergenciaAsignadaDesdeCola(EventoDominio):
    emergencia_id: str
    ambulancia_id: str
    paciente: str
    gravedad: Gravedad
    tipo_ambulancia: TipoAmbulancia


@dataclass(frozen=True, kw_only=True)
class EstadoAmbulanciaCambiado(EventoDominio):
    ambulancia_id: str
    estado_anterior: EstadoAmbulanciaNombre
    estado_nuevo: EstadoAmbulanciaNombre


@dataclass(frozen=True, kw_only=True)
class EmergenciaCerrada(EventoDominio):
    emergencia_id: str
    ambulancia_id: str | None


@dataclass(frozen=True, kw_only=True)
class EmergenciaCancelada(EventoDominio):
    emergencia_id: str
    paciente: str


@dataclass(frozen=True, kw_only=True)
class TriajeRealizado(EventoDominio):
    emergencia_id: str
    gravedad: Gravedad
    regla_aplicada: str
    motivo: str
    origen: OrigenTriaje
