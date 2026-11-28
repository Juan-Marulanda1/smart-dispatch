from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from adapters.entrada.api.dependencias import obtener_sistema
from adapters.entrada.api.esquemas import ErrorResponse
from application.puertos.entrada import EstadoSimulacionDTO, SimularTiempoUseCase
from bootstrap import Sistema
from domain.errores import TransicionInvalidaError

router = APIRouter(prefix="/simulacion", tags=["Simulación"])


class SimulacionResponse(BaseModel):
    hora_simulada: datetime

    @classmethod
    def desde_dto(cls, dto: EstadoSimulacionDTO) -> "SimulacionResponse":
        return cls(hora_simulada=dto.hora_simulada)


class AvanzarRequest(BaseModel):
    segundos: float = Field(gt=0, le=3600, description="Segundos simulados a avanzar")


def _simulacion(sistema: Sistema) -> SimularTiempoUseCase:
    if sistema.simulacion is None:
        raise TransicionInvalidaError("La simulación requiere SMART_DISPATCH_RELOJ=simulado")
    return sistema.simulacion


@router.get("", response_model=SimulacionResponse, summary="Hora simulada actual",
            responses={409: {"model": ErrorResponse}})
async def estado_simulacion(sistema: Sistema = Depends(obtener_sistema)) -> SimulacionResponse:
    return SimulacionResponse.desde_dto(_simulacion(sistema).estado())


@router.post("/avanzar", response_model=SimulacionResponse,
             summary="Avanzar el tiempo simulado (mueve ambulancias y encadena estados)",
             responses={409: {"model": ErrorResponse}})
async def avanzar(
    cuerpo: AvanzarRequest, sistema: Sistema = Depends(obtener_sistema)
) -> SimulacionResponse:
    return SimulacionResponse.desde_dto(_simulacion(sistema).avanzar(cuerpo.segundos))
