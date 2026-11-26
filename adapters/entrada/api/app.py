from fastapi import FastAPI

from adapters.entrada.api import rutas_ambulancias, rutas_emergencias, rutas_hospitales
from adapters.entrada.api.manejo_errores import registrar_manejadores
from bootstrap import Sistema, construir_sistema

DESCRIPCION = """
Motor de triaje y despacho de ambulancias (arquitectura hexagonal).

Esta API es un **adaptador primario**: traduce HTTP a los casos de uso de la capa de
aplicación; no contiene reglas de negocio. Errores de dominio: `404` recurso no encontrado,
`409` transición no permitida, `422` datos inválidos, con cuerpo `{"error", "detalle"}`.

Los umbrales de triaje son **ilustrativos** (académicos), no criterio clínico.
"""


def crear_app(sistema: Sistema | None = None) -> FastAPI:
    """Si no recibe `sistema`, lo arma con la configuración del entorno
    (SMART_DISPATCH_PERSISTENCIA / SMART_DISPATCH_DB)."""
    app = FastAPI(title="Smart Dispatch", version="2.0.0", description=DESCRIPCION)
    app.state.sistema = sistema if sistema is not None else construir_sistema()
    registrar_manejadores(app)
    app.include_router(rutas_emergencias.router)
    app.include_router(rutas_emergencias.router_triaje)
    app.include_router(rutas_ambulancias.router)
    app.include_router(rutas_hospitales.router)

    @app.get("/salud", tags=["Salud"], summary="Comprobación de disponibilidad")
    async def salud() -> dict[str, str]:
        return {"estado": "ok"}

    return app


app = crear_app()
