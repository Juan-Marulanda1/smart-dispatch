from collections.abc import Callable

from fastapi import APIRouter, Depends, Query

from adapters.entrada.api.dependencias import obtener_sistema
from adapters.entrada.api.esquemas import (
    ErrorResponse,
    EstadoAmbulanciaApi,
)
from adapters.entrada.api.respuestas import (
    AmbulanciaResponse,
)
from application.puertos.entrada import CicloAmbulanciaUseCase
from bootstrap import Sistema
from domain.estados.estados_ambulancia import EstadoAmbulanciaNombre

router = APIRouter(prefix="/ambulancias", tags=["Ambulancias"])

_ERRORES = {
    404: {"model": ErrorResponse, "description": "Ambulancia no encontrada"},
    409: {"model": ErrorResponse, "description": "Transición no permitida en el estado actual"},
}


@router.get("", response_model=list[AmbulanciaResponse], summary="Listar ambulancias")
async def listar_ambulancias(
    estado: EstadoAmbulanciaApi | None = Query(None, description="Filtrar por estado"),
    sistema: Sistema = Depends(obtener_sistema),
) -> list[AmbulanciaResponse]:
    filtro = None if estado is None else EstadoAmbulanciaNombre[estado.value]
    return [
        AmbulanciaResponse.desde_dto(a)
        for a in sistema.consultar_ambulancias.listar_ambulancias(filtro)
    ]


@router.get(
    "/{ambulancia_id}",
    response_model=AmbulanciaResponse,
    summary="Obtener una ambulancia",
    responses={404: _ERRORES[404]},
)
async def obtener_ambulancia(
    ambulancia_id: str, sistema: Sistema = Depends(obtener_sistema)
) -> AmbulanciaResponse:
    return AmbulanciaResponse.desde_dto(
        sistema.consultar_ambulancias.obtener_ambulancia(ambulancia_id)
    )


# (ruta, acción del caso de uso, resumen). Cada transición es un endpoint POST idéntico en forma.
_TRANSICIONES: list[tuple[str, Callable[[CicloAmbulanciaUseCase, str], None], str]] = [
    ("llegada-escena", lambda c, i: c.registrar_llegada_a_escena(i), "Registrar llegada a la escena"),
    ("traslado", lambda c, i: c.iniciar_traslado(i), "Iniciar traslado al hospital"),
    ("llegada-hospital", lambda c, i: c.registrar_llegada_a_hospital(i), "Registrar llegada al hospital"),
    ("liberar", lambda c, i: c.liberar(i), "Liberar la ambulancia (y atender la cola)"),
    ("mantenimiento", lambda c, i: c.enviar_a_mantenimiento(i), "Enviar a mantenimiento"),
    ("fin-mantenimiento", lambda c, i: c.finalizar_mantenimiento(i), "Finalizar mantenimiento"),
]


def _registrar_transicion(
    ruta: str, accion: Callable[[CicloAmbulanciaUseCase, str], None], resumen: str
) -> None:
    async def endpoint(
        ambulancia_id: str, sistema: Sistema = Depends(obtener_sistema)
    ) -> AmbulanciaResponse:
        accion(sistema.ciclo_ambulancia, ambulancia_id)
        return AmbulanciaResponse.desde_dto(
            sistema.consultar_ambulancias.obtener_ambulancia(ambulancia_id)
        )

    router.add_api_route(
        f"/{{ambulancia_id}}/{ruta}",
        endpoint,
        methods=["POST"],
        response_model=AmbulanciaResponse,
        summary=resumen,
        responses=_ERRORES,
        name=ruta.replace("-", "_"),
    )


for _ruta, _accion, _resumen in _TRANSICIONES:
    _registrar_transicion(_ruta, _accion, _resumen)
