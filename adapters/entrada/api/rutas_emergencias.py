from fastapi import APIRouter, Depends, Query, Response

from adapters.entrada.api.dependencias import obtener_sistema
from adapters.entrada.api.esquemas import (
    ErrorResponse,
    EstadoEmergenciaApi,
    RegistrarEmergenciaRequest,
    SignosVitalesEsquema,
)
from adapters.entrada.api.respuestas import (
    EmergenciaResponse,
    PendienteResponse,
    ReasignacionResponse,
    TriajeResponse,
)
from bootstrap import Sistema
from domain.estados.estados_emergencia import EstadoEmergenciaNombre

router = APIRouter(prefix="/emergencias", tags=["Emergencias"])
router_triaje = APIRouter(prefix="/triaje", tags=["Triaje"])

# 202 = aceptada pero aún sin ambulancia (en cola); cualquier otro estado = 201.
_CODIGO_POR_ESTADO = {EstadoEmergenciaNombre.EN_ESPERA: 202}
_ERRORES = {
    404: {"model": ErrorResponse, "description": "Recurso no encontrado"},
    409: {"model": ErrorResponse, "description": "Transición no permitida en el estado actual"},
    422: {"model": ErrorResponse, "description": "Datos inválidos"},
}


@router.post(
    "",
    response_model=EmergenciaResponse,
    status_code=201,
    summary="Registrar una emergencia",
    description=(
        "Clasifica (manual o por signos vitales), despacha la mejor ambulancia y reserva cama. "
        "**201** si quedó asignada; **202** si no hay unidades y quedó en la cola de espera."
    ),
    responses={202: {"model": EmergenciaResponse, "description": "En espera de ambulancia"},
               422: _ERRORES[422]},
)
async def registrar_emergencia(
    peticion: RegistrarEmergenciaRequest,
    respuesta: Response,
    sistema: Sistema = Depends(obtener_sistema),
) -> EmergenciaResponse:
    resultado = sistema.registrar_emergencia.ejecutar(peticion.a_comando())
    emergencia = sistema.consultar_emergencias.obtener_emergencia(resultado.emergencia_id)
    respuesta.status_code = _CODIGO_POR_ESTADO.get(emergencia.estado, 201)
    return EmergenciaResponse.desde_dto(emergencia)


@router.get("", response_model=list[EmergenciaResponse], summary="Listar emergencias")
async def listar_emergencias(
    estado: EstadoEmergenciaApi | None = Query(None, description="Filtrar por estado"),
    sistema: Sistema = Depends(obtener_sistema),
) -> list[EmergenciaResponse]:
    filtro = None if estado is None else EstadoEmergenciaNombre[estado.value]
    return [
        EmergenciaResponse.desde_dto(e)
        for e in sistema.consultar_emergencias.listar_emergencias(filtro)
    ]


@router.get(
    "/pendientes",
    response_model=list[PendienteResponse],
    summary="Cola de emergencias en espera",
    description="Ordenadas por gravedad y, a igual gravedad, por antigüedad.",
)
async def listar_pendientes(
    sistema: Sistema = Depends(obtener_sistema),
) -> list[PendienteResponse]:
    return [PendienteResponse.desde_dto(p) for p in sistema.listar_pendientes.ejecutar()]


@router.get(
    "/{emergencia_id}",
    response_model=EmergenciaResponse,
    summary="Obtener una emergencia",
    responses={404: _ERRORES[404]},
)
async def obtener_emergencia(
    emergencia_id: str, sistema: Sistema = Depends(obtener_sistema)
) -> EmergenciaResponse:
    return EmergenciaResponse.desde_dto(
        sistema.consultar_emergencias.obtener_emergencia(emergencia_id)
    )


@router.post(
    "/{emergencia_id}/cancelar",
    response_model=EmergenciaResponse,
    summary="Cancelar una emergencia",
    description="Solo si está RECIBIDA o EN_ESPERA; una ya asignada devuelve 409.",
    responses={404: _ERRORES[404], 409: _ERRORES[409]},
)
async def cancelar_emergencia(
    emergencia_id: str, sistema: Sistema = Depends(obtener_sistema)
) -> EmergenciaResponse:
    sistema.cancelar_emergencia.cancelar_emergencia(emergencia_id)
    return EmergenciaResponse.desde_dto(
        sistema.consultar_emergencias.obtener_emergencia(emergencia_id)
    )


@router.post(
    "/{emergencia_id}/reasignar-hospital",
    response_model=ReasignacionResponse,
    summary="Buscar hospital para una emergencia sin destino",
    description="Para emergencias despachadas que quedaron sin hospital por falta de capacidad.",
    responses={404: _ERRORES[404], 409: _ERRORES[409]},
)
async def reasignar_hospital(
    emergencia_id: str, sistema: Sistema = Depends(obtener_sistema)
) -> ReasignacionResponse:
    return ReasignacionResponse.desde_resultado(
        sistema.reasignar_hospital.reasignar_hospital(emergencia_id)
    )


@router_triaje.post(
    "/evaluar",
    response_model=TriajeResponse,
    summary="Previsualizar el triaje (no registra nada)",
    description="Devuelve la gravedad, la regla que respondió y el motivo.",
    responses={422: _ERRORES[422]},
)
async def evaluar_triaje(
    signos: SignosVitalesEsquema, sistema: Sistema = Depends(obtener_sistema)
) -> TriajeResponse:
    return TriajeResponse.desde_dominio(sistema.evaluar_triaje.ejecutar(signos.a_dominio()))
