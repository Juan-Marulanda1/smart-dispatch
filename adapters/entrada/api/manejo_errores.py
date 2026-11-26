"""Traducción de errores de dominio a HTTP: un diccionario y un único manejador."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from domain.errores import (
    DatosInvalidosError,
    ErrorDominio,
    RecursoNoEncontradoError,
    TransicionInvalidaError,
    TriajeNoSoportadoError,
)

CODIGOS_HTTP: dict[type[ErrorDominio], int] = {
    RecursoNoEncontradoError: 404,
    TransicionInvalidaError: 409,
    DatosInvalidosError: 422,
    TriajeNoSoportadoError: 422,
}
CODIGO_POR_DEFECTO = 500


def _cuerpo(tipo: str, detalle: str) -> dict[str, str]:
    return {"error": tipo, "detalle": detalle}


async def manejar_error_dominio(request: Request, error: ErrorDominio) -> JSONResponse:
    codigo = next(
        (CODIGOS_HTTP[t] for t in type(error).__mro__ if t in CODIGOS_HTTP),
        CODIGO_POR_DEFECTO,
    )
    return JSONResponse(status_code=codigo, content=_cuerpo(type(error).__name__, str(error)))


async def manejar_validacion(request: Request, error: RequestValidationError) -> JSONResponse:
    detalle = "; ".join(
        f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in error.errors()
    )
    return JSONResponse(status_code=422, content=_cuerpo("ValidacionError", detalle))


def registrar_manejadores(app: FastAPI) -> None:
    app.add_exception_handler(ErrorDominio, manejar_error_dominio)
    app.add_exception_handler(RequestValidationError, manejar_validacion)
