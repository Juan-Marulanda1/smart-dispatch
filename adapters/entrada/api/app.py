import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from adapters.entrada.api import (
    rutas_ambulancias,
    rutas_emergencias,
    rutas_hospitales,
    rutas_simulacion,
)
from adapters.entrada.api.manejo_errores import registrar_manejadores
from bootstrap import Sistema, construir_sistema

DESCRIPCION = """
Motor de triaje y despacho de ambulancias (arquitectura hexagonal).

Esta API es un **adaptador primario**: traduce HTTP a los casos de uso de la capa de
aplicación; no contiene reglas de negocio. Errores de dominio: `404` recurso no encontrado,
`409` transición no permitida, `422` datos inválidos, con cuerpo `{"error", "detalle"}`.

Los umbrales de triaje son **ilustrativos** (académicos), no criterio clínico.
"""

ORIGENES_POR_DEFECTO = "http://localhost:5173,http://127.0.0.1:5173"


def origenes_permitidos(valor: str | None = None) -> list[str]:
    """Orígenes del frontend (Fase 9) que pueden llamar a la API desde el navegador.
    Se leen de SMART_DISPATCH_CORS, separados por coma."""
    crudo = valor if valor is not None else os.environ.get("SMART_DISPATCH_CORS", ORIGENES_POR_DEFECTO)
    return [o.strip() for o in crudo.split(",") if o.strip()]


def crear_app(sistema: Sistema | None = None, origenes: list[str] | None = None) -> FastAPI:
    """Si no recibe `sistema`, lo arma con la configuración del entorno
    (SMART_DISPATCH_PERSISTENCIA / SMART_DISPATCH_DB)."""
    app = FastAPI(title="Smart Dispatch", version="2.0.0", description=DESCRIPCION)
    app.state.sistema = sistema if sistema is not None else construir_sistema()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origenes if origenes is not None else origenes_permitidos(),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    registrar_manejadores(app)
    app.include_router(rutas_emergencias.router)
    app.include_router(rutas_emergencias.router_triaje)
    app.include_router(rutas_ambulancias.router)
    app.include_router(rutas_hospitales.router)
    app.include_router(rutas_simulacion.router)

    @app.get("/salud", tags=["Salud"], summary="Comprobación de disponibilidad")
    async def salud() -> dict[str, str]:
        return {"estado": "ok"}

    return app


app = crear_app()
