"""Enums derivados y modelos pydantic de REQUEST (las respuestas están en respuestas.py). Pydantic SOLO existe en este paquete.

Los enums del dominio se exponen por NOMBRE (ROJO, ALERTA, ...) mediante enums
derivados automáticamente, para no repetir cadenas a mano ni filtrar valores
internos (p. ej. Gravedad.ROJO = 1).
"""
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from application.puertos.entrada import RegistrarEmergenciaComando
from domain.estados.estados_ambulancia import EstadoAmbulanciaNombre
from domain.estados.estados_emergencia import EstadoEmergenciaNombre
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
