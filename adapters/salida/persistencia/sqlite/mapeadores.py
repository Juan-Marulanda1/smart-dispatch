"""Conversión fila <-> entidad. Vive aquí (adaptador) para que el dominio ignore SQLite.

Los estados se reconstruyen con `estado_*_desde_nombre` (diccionario), sin `if`.
"""
import json
import sqlite3
from collections.abc import Callable
from datetime import datetime
from typing import TypeVar

from domain.entidades.ambulancia import Ambulancia
from domain.entidades.emergencia import Emergencia
from domain.entidades.hospital import Hospital
from domain.estados.estados_ambulancia import (
    EstadoAmbulanciaNombre,
    estado_ambulancia_desde_nombre,
)
from domain.estados.estados_emergencia import (
    EstadoEmergenciaNombre,
    estado_emergencia_desde_nombre,
)
from domain.value_objects import (
    Especialidad,
    Gravedad,
    NivelConsciencia,
    OrigenTriaje,
    SignosVitales,
    TipoAmbulancia,
    Ubicacion,
)

T = TypeVar("T")

COLUMNAS_AMBULANCIA = ("id", "tipo", "latitud", "longitud", "estado", "emergencia_asignada_id")
COLUMNAS_EMERGENCIA = (
    "id", "paciente", "latitud", "longitud", "gravedad", "recibida_en", "ambulancia_id",
    "estado", "asignada_en", "cerrada_en", "signos_vitales", "motivo_triaje",
    "origen_triaje", "especialidad_requerida", "hospital_destino_id", "requiere_uci",
)
COLUMNAS_HOSPITAL = (
    "id", "nombre", "latitud", "longitud", "especialidades", "camas_disponibles",
    "camas_uci_disponibles", "capacidad_camas", "capacidad_uci",
)


def sql_upsert(tabla: str, columnas: tuple[str, ...]) -> str:
    """Upsert que conserva el rowid (y por tanto el orden de inserción)."""
    marcas = ", ".join(f":{c}" for c in columnas)
    cambios = ", ".join(f"{c}=excluded.{c}" for c in columnas if c != "id")
    return (
        f"INSERT INTO {tabla} ({', '.join(columnas)}) VALUES ({marcas}) "
        f"ON CONFLICT(id) DO UPDATE SET {cambios}"
    )


def _opcional(convertir: Callable[[object], T], valor: object) -> T | None:
    return None if valor is None else convertir(valor)


# --- Ambulancia ---------------------------------------------------------------

def ambulancia_a_fila(a: Ambulancia) -> dict:
    return {
        "id": a.id,
        "tipo": a.tipo.value,
        "latitud": a.ubicacion.latitud,
        "longitud": a.ubicacion.longitud,
        "estado": a.estado.nombre.value,
        "emergencia_asignada_id": a.emergencia_asignada_id,
    }


def fila_a_ambulancia(f: sqlite3.Row) -> Ambulancia:
    return Ambulancia(
        id=f["id"],
        tipo=TipoAmbulancia(f["tipo"]),
        ubicacion=Ubicacion(f["latitud"], f["longitud"]),
        estado=estado_ambulancia_desde_nombre(EstadoAmbulanciaNombre(f["estado"])),
        emergencia_asignada_id=f["emergencia_asignada_id"],
    )


# --- Emergencia ---------------------------------------------------------------

def _signos_a_json(s: SignosVitales) -> str:
    return json.dumps(
        {
            "respira": s.respira,
            "frecuencia_cardiaca": s.frecuencia_cardiaca,
            "saturacion_o2": s.saturacion_o2,
            "nivel_consciencia": s.nivel_consciencia.value,
            "sangrado_activo": s.sangrado_activo,
            "puede_caminar": s.puede_caminar,
        }
    )


def _json_a_signos(texto: str) -> SignosVitales:
    d = json.loads(texto)
    d["nivel_consciencia"] = NivelConsciencia(d["nivel_consciencia"])
    return SignosVitales(**d)


def emergencia_a_fila(e: Emergencia) -> dict:
    return {
        "id": e.id,
        "paciente": e.paciente,
        "latitud": e.ubicacion.latitud,
        "longitud": e.ubicacion.longitud,
        "gravedad": e.gravedad.name,
        "recibida_en": e.recibida_en.isoformat(),
        "ambulancia_id": e.ambulancia_id,
        "estado": e.estado.nombre.value,
        "asignada_en": _opcional(datetime.isoformat, e.asignada_en),
        "cerrada_en": _opcional(datetime.isoformat, e.cerrada_en),
        "signos_vitales": _opcional(_signos_a_json, e.signos_vitales),
        "motivo_triaje": e.motivo_triaje,
        "origen_triaje": _opcional(lambda o: o.value, e.origen_triaje),
        "especialidad_requerida": e.especialidad_requerida.value,
        "hospital_destino_id": e.hospital_destino_id,
        "requiere_uci": int(e.requiere_uci),
    }


def fila_a_emergencia(f: sqlite3.Row) -> Emergencia:
    return Emergencia(
        id=f["id"],
        paciente=f["paciente"],
        ubicacion=Ubicacion(f["latitud"], f["longitud"]),
        gravedad=Gravedad[f["gravedad"]],
        recibida_en=datetime.fromisoformat(f["recibida_en"]),
        ambulancia_id=f["ambulancia_id"],
        estado=estado_emergencia_desde_nombre(EstadoEmergenciaNombre(f["estado"])),
        asignada_en=_opcional(datetime.fromisoformat, f["asignada_en"]),
        cerrada_en=_opcional(datetime.fromisoformat, f["cerrada_en"]),
        signos_vitales=_opcional(_json_a_signos, f["signos_vitales"]),
        motivo_triaje=f["motivo_triaje"],
        origen_triaje=_opcional(OrigenTriaje, f["origen_triaje"]),
        especialidad_requerida=Especialidad(f["especialidad_requerida"]),
        hospital_destino_id=f["hospital_destino_id"],
        requiere_uci=bool(f["requiere_uci"]),
    )


# --- Hospital -----------------------------------------------------------------

def hospital_a_fila(h: Hospital) -> dict:
    return {
        "id": h.id,
        "nombre": h.nombre,
        "latitud": h.ubicacion.latitud,
        "longitud": h.ubicacion.longitud,
        "especialidades": json.dumps(sorted(e.value for e in h.especialidades)),
        "camas_disponibles": h.camas_disponibles,
        "camas_uci_disponibles": h.camas_uci_disponibles,
        "capacidad_camas": h.capacidad_camas,
        "capacidad_uci": h.capacidad_uci,
    }


def fila_a_hospital(f: sqlite3.Row) -> Hospital:
    return Hospital(
        id=f["id"],
        nombre=f["nombre"],
        ubicacion=Ubicacion(f["latitud"], f["longitud"]),
        especialidades=frozenset(Especialidad(v) for v in json.loads(f["especialidades"])),
        camas_disponibles=f["camas_disponibles"],
        camas_uci_disponibles=f["camas_uci_disponibles"],
        capacidad_camas=f["capacidad_camas"],
        capacidad_uci=f["capacidad_uci"],
    )
