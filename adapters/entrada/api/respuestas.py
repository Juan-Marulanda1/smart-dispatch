"""Modelos pydantic de RESPUESTA (y su conversión desde DTOs de la aplicación)."""
from datetime import datetime

from pydantic import BaseModel, Field

from adapters.entrada.api.esquemas import (
    EspecialidadApi,
    EstadoAmbulanciaApi,
    EstadoEmergenciaApi,
    GravedadApi,
    OrigenTriajeApi,
    TipoAmbulanciaApi,
)
from application.puertos.entrada import (
    AmbulanciaDTO,
    EmergenciaDTO,
    HospitalDTO,
    PendienteDTO,
    ResultadoReasignacion,
)
from domain.triaje.reglas import ResultadoTriaje
from domain.value_objects import OrigenTriaje


class EmergenciaResponse(BaseModel):
    id: str = Field(examples=["EMG-0001"])
    paciente: str
    latitud: float
    longitud: float
    gravedad: GravedadApi
    estado: EstadoEmergenciaApi
    ambulancia_id: str | None
    hospital_destino_id: str | None = Field(description="None si no hay destino (NEGRO o sin capacidad)")
    especialidad_requerida: EspecialidadApi
    requiere_uci: bool
    motivo_triaje: str | None
    origen_triaje: OrigenTriajeApi | None
    recibida_en: datetime
    asignada_en: datetime | None
    cerrada_en: datetime | None

    @classmethod
    def desde_dto(cls, d: EmergenciaDTO) -> "EmergenciaResponse":
        return cls(
            id=d.id, paciente=d.paciente, latitud=d.latitud, longitud=d.longitud,
            gravedad=GravedadApi(d.gravedad.name), estado=EstadoEmergenciaApi(d.estado.name),
            ambulancia_id=d.ambulancia_id, hospital_destino_id=d.hospital_destino_id,
            especialidad_requerida=EspecialidadApi(d.especialidad_requerida.name),
            requiere_uci=d.requiere_uci, motivo_triaje=d.motivo_triaje,
            origen_triaje=_opcional_origen(d.origen_triaje),
            recibida_en=d.recibida_en, asignada_en=d.asignada_en, cerrada_en=d.cerrada_en,
        )


def _opcional_origen(o: OrigenTriaje | None) -> OrigenTriajeApi | None:
    return None if o is None else OrigenTriajeApi(o.name)


class PendienteResponse(BaseModel):
    emergencia_id: str
    paciente: str
    gravedad: GravedadApi
    posicion: int = Field(description="1 = la siguiente en ser atendida")
    minutos_espera: int

    @classmethod
    def desde_dto(cls, d: PendienteDTO) -> "PendienteResponse":
        return cls(
            emergencia_id=d.emergencia_id, paciente=d.paciente,
            gravedad=GravedadApi(d.gravedad.name), posicion=d.posicion,
            minutos_espera=d.minutos_espera,
        )


class AmbulanciaResponse(BaseModel):
    id: str = Field(examples=["AMB-01"])
    tipo: TipoAmbulanciaApi
    latitud: float
    longitud: float
    estado: EstadoAmbulanciaApi
    emergencia_asignada_id: str | None

    @classmethod
    def desde_dto(cls, d: AmbulanciaDTO) -> "AmbulanciaResponse":
        return cls(
            id=d.id, tipo=TipoAmbulanciaApi(d.tipo.name), latitud=d.latitud,
            longitud=d.longitud, estado=EstadoAmbulanciaApi(d.estado.name),
            emergencia_asignada_id=d.emergencia_asignada_id,
        )


class HospitalResponse(BaseModel):
    id: str = Field(examples=["HOS-02"])
    nombre: str
    latitud: float
    longitud: float
    especialidades: list[EspecialidadApi]
    camas_disponibles: int
    camas_uci_disponibles: int
    capacidad_camas: int
    capacidad_uci: int

    @classmethod
    def desde_dto(cls, d: HospitalDTO) -> "HospitalResponse":
        return cls(
            id=d.id, nombre=d.nombre, latitud=d.latitud, longitud=d.longitud,
            especialidades=[EspecialidadApi(e.name) for e in sorted(d.especialidades, key=lambda e: e.name)],
            camas_disponibles=d.camas_disponibles, camas_uci_disponibles=d.camas_uci_disponibles,
            capacidad_camas=d.capacidad_camas, capacidad_uci=d.capacidad_uci,
        )


class TriajeResponse(BaseModel):
    gravedad: GravedadApi
    regla_aplicada: str = Field(examples=["ReglaSaturacionCritica"])
    motivo: str

    @classmethod
    def desde_dominio(cls, r: ResultadoTriaje) -> "TriajeResponse":
        return cls(
            gravedad=GravedadApi(r.gravedad.name), regla_aplicada=r.regla_aplicada, motivo=r.motivo
        )


class ReasignacionResponse(BaseModel):
    emergencia_id: str
    hospital_id: str | None = Field(description="None si sigue sin haber capacidad")

    @classmethod
    def desde_resultado(cls, r: ResultadoReasignacion) -> "ReasignacionResponse":
        return cls(emergencia_id=r.emergencia_id, hospital_id=r.hospital_id)
