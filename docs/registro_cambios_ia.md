# Registro de cambios asistidos por IA

Formato por entrada:

```markdown
## Fase N — <título>
- **Prompt dado a Claude Code:** <copiar literal>
- **Qué generó / qué decidió Claude Code:** <resumen breve y honesto, incluyendo alternativas que descartó>
- **Archivos tocados:** ...
- **Auditoría del equipo:** _(PENDIENTE — la escriben los estudiantes)_
```

---

## Fase 0 — Preparación
- **Prompt dado a Claude Code:** Lee CLAUDE.md y PLAN_IMPLEMENTACION.md y ejecuta la Fase 0
- **Qué generó / qué decidió Claude Code:** Inicializó el repositorio git y creó un primer commit con el código tal cual estaba (`fase 0: estado inicial`), excluyendo los `__pycache__` (vía `.git/info/exclude`, para que nunca entren al control de versiones). Después creó `.gitignore`, `requirements.txt` (sin versiones fijadas, tal como lista el plan), `pytest.ini` y este registro. No tocó código fuente. Alternativa descartada: crear el `.gitignore` antes del primer commit; se dejó después para que el commit inicial refleje el estado original sin añadidos.
- **Archivos tocados:** `.gitignore`, `requirements.txt`, `pytest.ini`, `docs/registro_cambios_ia.md`
- **Auditoría del equipo:** _(PENDIENTE — la escriben los estudiantes)_

## Fase 1 — Corrección base + tests (D1–D9)
- **Prompt dado a Claude Code:** sigue con la fase 1
- **Qué generó / qué decidió Claude Code:** Implementó las secciones 1.1–1.11 del plan: value objects (`Gravedad`, `TipoAmbulancia`, `Ubicacion` con Haversine), errores de dominio, entidades y State de ambulancia en subpaquetes, eventos tipados, puertos de salida y de entrada, `EstrategiaDespacho` (Template Method) con Rojo/Amarillo, `RegistroEstrategiasDespacho`, `BusEventos`, `DespachoService` y `CicloAmbulanciaService`, repos en memoria con `deepcopy`, notificadores con diccionario `{TipoEvento: formateador}`, `RelojSistemaAdapter`, `bootstrap.py`, `datos_iniciales.py`, `main.py` y 27 tests. Decisiones propias: (1) `ResultadoDespacho.estado` sigue siendo `str` como pide el plan, pero su valor sale de un Enum temporal `EstadoResultado` (ASIGNADA / SIN_UNIDADES) que la Fase 2/3 reemplaza por el estado real de la emergencia; (2) cuando no hay unidades, ya no se lanza excepción: se guarda la emergencia y se publica `SinUnidadesDisponibles` (la cola real llega en la Fase 3); (3) `BusEventos` guarda los fallos de observadores en `errores_observadores` en lugar de usar `logging`; (4) la demo de State se hace liberando por el caso de uso una ambulancia ya DISPONIBLE (no hay caso de uso para "despachar una ocupada"); (5) `AuditoriaLogAdapter` reutiliza el diccionario de formateadores del notificador de hospital para no duplicarlo; (6) los estados solo tienen DISPONIBLE y EN_CAMINO: el resto es Fase 2. Alternativa descartada: mantener `RepositorioFlotaPort` con alias; se renombró directamente a `RepositorioAmbulanciasPort` (D8: `obtener` por id).
- **Archivos tocados:** eliminados `domain/{entities,ports,states,strategies}.py` y `adapters/{memoria_repositorio,notificadores}.py`; nuevos `domain/{value_objects,errores,eventos}.py`, `domain/entidades/`, `domain/estados/`, `domain/estrategias/`, `domain/puertos/`, `application/{registros,bus_eventos,ciclo_ambulancia_service}.py`, `application/puertos/entrada.py`, `adapters/salida/**`, `bootstrap.py`, `datos_iniciales.py`, `tests/**`; modificados `application/despacho_service.py`, `main.py`.
- **Auditoría del equipo:** _(PENDIENTE — la escriben los estudiantes)_
