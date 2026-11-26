"""Modelos pydantic de request/response. Pydantic SOLO existe en este paquete.

Los enums del dominio se exponen por NOMBRE (ROJO, ALERTA, ...) mediante enums
derivados automáticamente, para no repetir cadenas a mano ni filtrar valores
internos (p. ej. Gravedad.ROJO = 1).
"""
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from application.puertos.entrada import (
    AmbulanciaDTO,
    EmergenciaDTO,
    HospitalDTO,
    PendienteDTO,
    RegistrarEmergenciaComando,
    ResultadoReasignacion,
)
from domain.estados.estados_ambulancia import EstadoAmbulanciaNombre
from domain.estados.estados_emergencia import EstadoEmergenciaNombre
from domain.triaje.reglas import ResultadoTriaje
from domain.value_objects import (
    Especialidad,
    Gravedad,
    NivelConsciencia,
    OrigenTriaje,
    SignosVitales,
    TipoAmbulancia,
)


def _por_nombre(enum_dominio: type[Enum]) -> type[Enum]:
    return Enum(
        f"{enum_dominio.__name__}Api", {m.name: m.name for m in enum_dominio}, type=str
    )


GravedadApi = _por_nombre(Gravedad)
EspecialidadApi = _por_nombre(Especialidad)
NivelConscienciaApi = _por_nombre(NivelConsciencia)
OrigenTriajeApi = _por_nombre(OrigenTriaje)
TipoAmbulanciaApi = _por_nombre(TipoAmbulancia)
EstadoAmbulanciaApi = _por_nombre(EstadoAmbulanciaNombre)
EstadoEmergenciaApi = _por_nombre(EstadoEmergenciaNombre)


class ErrorResponse(BaseModel):
    error: str = Field(description="Tipo del error de dominio", examples=["TransicionInvalidaError"])
    detalle: str = Field(description="Mensaje legible", examples=["No se puede liberar: AMB-02 está DISPONIBLE"])


# --- Requests -----------------------------------------------------------------

class SignosVitalesEsquema(BaseModel):
    """Signos vitales para el triaje automático (umbrales académicos, no clínicos)."""

    respira: bool
    frecuencia_cardiaca: int = Field(ge=0, le=300, description="Latidos por minuto")
    saturacion_o2: int = Field(ge=0, le=100, description="SpO2 en %")
    nivel_consciencia: NivelConscienciaApi = Field(description="Escala AVPU")
    sangrado_activo: bool = False
    puede_caminar: bool = True

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "respira": True,
                    "frecuencia_cardiaca": 95,
                    "saturacion_o2": 85,
                    "nivel_consciencia": "ALERTA",
                    "sangrado_activo": False,
                    "puede_caminar": True,
                }
            ]
        }
    )

    def a_dominio(self) -> SignosVitales:
        return SignosVitales(
            respira=self.respira,
            frecuencia_cardiaca=self.frecuencia_cardiaca,
            saturacion_o2=self.saturacion_o2,
            nivel_consciencia=NivelConsciencia[self.nivel_consciencia.value],
            sangrado_activo=self.sangrado_activo,
            puede_caminar=self.puede_caminar,
        )


class RegistrarEmergenciaRequest(BaseModel):
    """Envíe `gravedad` (decisión manual) o `signos_vitales` (triaje automático). Si vienen
    ambos, manda la gravedad manual."""

    paciente: str = Field(min_length=1, description="Nombre del paciente")
    latitud: float = Field(ge=-90, le=90)
    longitud: float = Field(ge=-180, le=180)
    gravedad: GravedadApi | None = Field(None, description="Decisión manual del operador")
    signos_vitales: SignosVitalesEsquema | None = None
    especialidad: EspecialidadApi = Field(EspecialidadApi.GENERAL, description="Especialidad requerida")

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"paciente": "Carlos Pérez", "latitud": 4.836, "longitud": -75.679, "gravedad": "ROJO"},
                {
                    "paciente": "Ana Gómez",
                    "latitud": 4.807,
                    "longitud": -75.708,
                    "especialidad": "PEDIATRIA",
                    "signos_vitales": {
                        "respira": True,
                        "frecuencia_cardiaca": 80,
                        "saturacion_o2": 97,
                        "nivel_consciencia": "ALERTA",
                        "puede_caminar": False,
                    },
                },
            ]
        }
    )

    def a_comando(self) -> RegistrarEmergenciaComando:
        return RegistrarEmergenciaComando(
            paciente=self.paciente,
            latitud=self.latitud,
            longitud=self.longitud,
            gravedad=_opcional_gravedad(self.gravedad),
            signos_vitales=_opcional_signos(self.signos_vitales),
            especialidad=Especialidad[self.especialidad.value],
        )


def _opcional_gravedad(g: GravedadApi | None) -> Gravedad | None:
    return None if g is None else Gravedad[g.value]


def _opcional_signos(s: SignosVitalesEsquema | None) -> SignosVitales | None:
    return None if s is None else s.a_dominio()


class AltaPacienteRequest(BaseModel):
    requiere_uci: bool = Field(False, description="True si el paciente ocupaba una cama UCI")


# --- Responses ----------------------------------------------------------------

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

    @classmethod
    def desde_dto(cls, d: HospitalDTO) -> "HospitalResponse":
        return cls(
            id=d.id, nombre=d.nombre, latitud=d.latitud, longitud=d.longitud,
            especialidades=[EspecialidadApi(e.name) for e in sorted(d.especialidades, key=lambda e: e.name)],
            camas_disponibles=d.camas_disponibles, camas_uci_disponibles=d.camas_uci_disponibles,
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
