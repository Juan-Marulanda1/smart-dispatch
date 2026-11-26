"""Errores de dominio. Los adaptadores los traducen a HTTP o a mensajes de consola."""


class ErrorDominio(Exception):
    """Base de todos los errores de negocio."""


class TransicionInvalidaError(ErrorDominio):
    """Se pidió una transición que el estado actual no permite."""


class RecursoNoEncontradoError(ErrorDominio):
    """El recurso solicitado (ambulancia, emergencia, ...) no existe."""


class TriajeNoSoportadoError(ErrorDominio):
    """No hay estrategia registrada para el nivel de gravedad indicado."""


class DatosInvalidosError(ErrorDominio):
    """Los datos de entrada violan una regla de validación."""
