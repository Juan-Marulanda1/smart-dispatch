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
