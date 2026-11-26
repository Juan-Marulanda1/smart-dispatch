from fastapi import APIRouter, Depends

from adapters.entrada.api.dependencias import obtener_sistema
from adapters.entrada.api.esquemas import (
    AltaPacienteRequest,
    ErrorResponse,
)
from adapters.entrada.api.respuestas import (
    HospitalResponse,
)
from bootstrap import Sistema

router = APIRouter(prefix="/hospitales", tags=["Hospitales"])


@router.get(
    "",
    response_model=list[HospitalResponse],
    summary="Listar hospitales con su capacidad actual",
)
async def listar_hospitales(
    sistema: Sistema = Depends(obtener_sistema),
) -> list[HospitalResponse]:
    return [HospitalResponse.desde_dto(h) for h in sistema.listar_hospitales.listar_hospitales()]


@router.post(
    "/{hospital_id}/alta-paciente",
    response_model=HospitalResponse,
    summary="Dar de alta a un paciente (devuelve una cama)",
    description="409 si el hospital no tiene camas ocupadas de ese tipo.",
    responses={
        404: {"model": ErrorResponse, "description": "Hospital no encontrado"},
        409: {"model": ErrorResponse, "description": "No hay camas ocupadas que liberar"},
    },
)
async def alta_paciente(
    hospital_id: str,
    peticion: AltaPacienteRequest | None = None,
    sistema: Sistema = Depends(obtener_sistema),
) -> HospitalResponse:
    requiere_uci = peticion.requiere_uci if peticion is not None else False
    sistema.liberar_cama.liberar_cama(hospital_id, requiere_uci)
    return HospitalResponse.desde_dto(sistema.listar_hospitales.obtener_hospital(hospital_id))
