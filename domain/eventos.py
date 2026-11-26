"""Eventos de dominio: llevan datos (ids, gravedad, tipo), nunca mensajes de texto.
El texto lo arma cada adaptador que los consume."""
from dataclasses import dataclass
from datetime import datetime

from domain.value_objects import Gravedad, TipoAmbulancia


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
class SinUnidadesDisponibles(EventoDominio):
    emergencia_id: str
    paciente: str
    gravedad: Gravedad
