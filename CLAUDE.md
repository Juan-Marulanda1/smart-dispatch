# Smart Dispatch — Instrucciones para Claude Code

Proyecto universitario (Arquitectura Cliente-Servidor, UTP). Motor de triaje y despacho de
ambulancias en **Python 3.11+** con **Arquitectura Hexagonal (Puertos y Adaptadores)**,
principios **SOLID** y patrones **GoF**. Lo evalúa un profesor que revisa estrictamente que la
arquitectura no se degrade. El plan de trabajo está en `PLAN_IMPLEMENTACION.md`: síguelo fase
por fase y no te adelantes.

## Reglas de arquitectura (no negociables)

1. **Dirección de dependencias:** `adapters → application → domain`. Nunca al revés.
   - `domain/` no importa nada de `application/`, `adapters/`, FastAPI, sqlite3, pydantic ni
     `print`/`logging`. Solo librería estándar pura (dataclasses, enum, abc, math, typing, datetime).
   - `application/` importa solo de `domain/`. Nada de FastAPI, sqlite3 ni pydantic.
   - `adapters/` puede importar de `application/` y `domain/`.
   - Toda la construcción de objetos concretos ocurre en `bootstrap.py` (composition root).
2. **Nada de `if/elif/match` para elegir comportamiento por tipo** (gravedad, estado, tipo de
   ambulancia, tipo de persistencia). Se resuelve con polimorfismo, registros/diccionarios
   inyectados o State/Strategy. Los `if` de validación de datos sí están permitidos.
3. **Nada de strings mágicos** para gravedad, tipo de ambulancia, estados o especialidades: usar
   los `Enum` de `domain/value_objects.py`.
4. **Errores de dominio** con excepciones propias de `domain/errores.py`
   (`TransicionInvalidaError`, `RecursoNoEncontradoError`, `TriajeNoSoportadoError`, ...).
   Nunca `RuntimeError`/`Exception` genéricas. Los adaptadores traducen a HTTP/consola.
5. **Sin estado global ni singletons.** Todo se inyecta por constructor.
6. Cada patrón GoF que se agregue debe llevar un docstring corto que diga **qué problema
   concreto resuelve** (la rúbrica lo exige).

## Convenciones

- Nombres de dominio en español (como el código existente), código PEP 8, type hints en todo.
- Un archivo por concepto; nada de archivos de más de ~200 líneas.
- Las fechas siempre vienen de `RelojPort` (nunca `datetime.now()` dentro de domain/application).

## Comandos

```bash
pip install -r requirements.txt
pytest -q                                   # todos los tests deben pasar al cerrar cada fase
python main.py                              # demo por consola
uvicorn adapters.entrada.api.app:app --reload   # API (a partir de la Fase 6)
SMART_DISPATCH_PERSISTENCIA=sqlite python main.py
```

Ejecuta los comandos desde `smart_dispatch_project/`.

## Al terminar cada fase

1. `pytest -q` en verde y `python main.py` funcionando.
2. Verificar la regla 1: `grep -rnE "^(from|import) (adapters|application|fastapi|sqlite3|pydantic)" domain/`
   no debe devolver nada, y `grep -rnE "^(from|import) (adapters|fastapi|sqlite3|pydantic)" application/` tampoco.
3. Añadir una entrada en `docs/registro_cambios_ia.md` (formato en el plan).
4. Hacer commit con el mensaje `fase N: <resumen>` y detenerse a esperar confirmación del equipo.
