# Decisiones de arquitectura

Cada decisión sigue el formato **contexto → decisión → alternativa descartada → consecuencia**.
Los diagramas están en [uml.md](uml.md) y el historial de cómo se construyó, en
[registro_cambios_ia.md](registro_cambios_ia.md).

---

## 1. Arquitectura hexagonal (Puertos y Adaptadores)

- **Contexto.** El sistema original tenía el servicio de despacho usado directamente desde `main.py`
  y las estrategias escritas dentro del servicio. Había que añadir persistencia y una API sin
  reescribir el núcleo.
- **Decisión.** Tres capas con dependencia hacia adentro: `adapters → application → domain`.
  `domain/` es Python puro (sin FastAPI, sqlite3, pydantic ni `print`). `application/` define los
  **puertos de entrada** (casos de uso) y usa los **puertos de salida** que declara el dominio.
  Los adaptadores implementan unos y consumen otros. La regla se verifica automáticamente en
  `tests/test_arquitectura.py`.
- **Alternativa descartada.** Arquitectura en capas clásica (API → servicios → repositorios
  concretos): habría dejado al servicio importando `sqlite3` o FastAPI y obligado a modificarlo
  para cambiar de almacenamiento.
- **Consecuencia.** La consola y la API comparten exactamente el mismo `bootstrap` y los mismos casos
  de uso; cambiar de memoria a SQLite es una variable de entorno. A cambio hay más archivos y
  más indirección (DTOs, puertos), que es el precio de la separación.

## 2. Registro de estrategias en el composition root

- **Contexto.** El servicio original elegía la estrategia con un diccionario propio y conocía las
  clases concretas: agregar VERDE o NEGRO obligaba a editarlo (viola OCP).
- **Decisión.** `RegistroEstrategiasDespacho` y `RegistroEstrategiasHospital` (indexados por
  `Gravedad`) se llenan **solo en `bootstrap.py`** y se inyectan. Una gravedad nueva es una clase
  nueva y una línea de registro.
- **Alternativa descartada.** `if/elif` o `match` por gravedad dentro del servicio; o un diccionario
  global importado por el servicio (acoplamiento a las clases concretas y estado global).
- **Consecuencia.** Se comprobó con VERDE/NEGRO: el diff de `domain/estrategias/despacho.py` fue de
  20 líneas añadidas y 0 borradas. Una gravedad sin estrategia registrada falla con
  `TriajeNoSoportadoError`, no con un `KeyError`.

## 3. La cola de espera es un estado en el repositorio, no una estructura aparte

- **Contexto.** Sin unidades disponibles, la emergencia original se perdía con un `RuntimeError`.
  Hay que atenderla cuando se libere una ambulancia, por orden de gravedad y antigüedad.
- **Decisión.** Las pendientes son las emergencias en estado `EN_ESPERA` del repositorio
  (`listar_en_espera()`); `PoliticaPrioridadCola` solo decide el orden. Tras `liberar` y
  `finalizar_mantenimiento` se llama a `procesar_cola()`, que no se detiene ante una pendiente
  incompatible.
- **Alternativa descartada.** Un `heapq` o lista en memoria dentro del servicio: habría dos fuentes
  de verdad y la cola se perdería al reiniciar con SQLite.
- **Consecuencia.** La cola sobrevive a reinicios (hay un test de integración). El envejecimiento de
  prioridad (opcional en el plan) no se implementó; encajaría como una segunda política
  inyectable.

## 4. Null Object para NEGRO (`SinHospitalDestino`)

- **Contexto.** El paciente en triaje NEGRO no se traslada: no hay hospital de destino.
- **Decisión.** `SinHospitalDestino` es una estrategia que devuelve `None`, y la interfaz expone
  `requiere_destino()` para distinguir "no aplica" de "no hay capacidad" (este último publica
  `SinCapacidadHospitalaria`).
- **Alternativa descartada.** `if gravedad == NEGRO` en el servicio: obliga a modificarlo cada vez
  que cambie la regla de a quién se traslada.
- **Consecuencia.** El flujo de despacho trata igual a todas las gravedades. Coste: la existencia
  de `requiere_destino()` es un detalle que hay que conocer al leer el asignador.

## 5. Eventos tipados en lugar de strings

- **Contexto.** El Observer original recibía mensajes ya formateados (`str`): cada observador
  recibía el mismo texto y no podía actuar sobre los datos.
- **Decisión.** Eventos de dominio como dataclasses inmutables (`AmbulanciaDespachada`,
  `HospitalAsignado`, ...) con ids, gravedad y tipo; el texto lo arma cada adaptador con un
  diccionario `{TipoEvento: formateador}`. `BusEventos` aísla los fallos de los observadores.
- **Alternativa descartada.** Mantener `notificar(mensaje: str)`: acopla el dominio al idioma y al
  formato de salida, y impide que un observador distinto (p. ej. una métrica) use los datos.
- **Consecuencia.** Agregar un evento exige tocar `domain/eventos.py` y, si se quiere mostrar, el
  diccionario de formateadores. Un observador que falla queda registrado en
  `BusEventos.errores_observadores` sin romper el caso de uso.

## 6. `sqlite3` de la librería estándar frente a SQLAlchemy

- **Contexto.** Hay que persistir tres agregados pequeños y demostrar que el puerto es
  intercambiable (LSP), sin sumar dependencias al núcleo.
- **Decisión.** `sqlite3` con SQL explícito, un repositorio por agregado y mapeadores fila ↔ entidad
  dentro del adaptador. Los estados se reconstruyen con diccionarios (`estado_*_desde_nombre`).
  Los identificadores usan una tabla `contadores` y `guardar` hace _upsert_ para conservar el orden
  de inserción, igual que el repositorio en memoria.
- **Alternativa descartada.** SQLAlchemy/ORM: el ORM tiende a "filtrar" sus modelos hacia el dominio
  y esconde justo el mapeo que se quiere mostrar; es una dependencia grande para tres tablas.
- **Consecuencia.** Los repositorios de memoria y SQLite pasan **la misma batería de tests de
  contrato**. Coste: SQL y mapeo escritos a mano, y sin migraciones (el esquema se crea con
  `CREATE TABLE IF NOT EXISTS`).

## 7. Unidad de trabajo (`UnidadDeTrabajoPort`)

- **Contexto.** Despachar guarda tres agregados (ambulancia, emergencia, hospital); un fallo a
  mitad dejaría datos incoherentes (ambulancia ocupada sin emergencia, cama reservada sin dueño).
- **Decisión.** Un puerto mínimo usado como `with uow:`. En SQLite es una transacción re-entrante
  (solo el bloque más externo confirma o deshace; un fallo interno deshace todo aunque el externo
  capture la excepción). En memoria es un no-op.
- **Alternativa descartada.** No implementarla y documentar la limitación (el plan lo permitía), o
  que cada repositorio confirme por su cuenta.
- **Consecuencia.** Hay un test que provoca un fallo a mitad del despacho y comprueba que no queda
  nada escrito. **Limitación conocida:** en memoria no hay rollback, así que un fallo a mitad de una
  operación deja escrituras parciales; solo SQLite es transaccional. Esto obligó a que los servicios
  reciban el puerto por constructor (cambio en `application/` respecto del plan original).

## 8. Consultas devuelven DTOs, no entidades

- **Contexto.** La API necesita listar y consultar emergencias, ambulancias y hospitales.
- **Decisión.** `ConsultasService` devuelve DTOs (`EmergenciaDTO`, `AmbulanciaDTO`, `HospitalDTO`,
  `PendienteDTO`) definidos en el puerto de entrada; los modelos pydantic viven solo en el adaptador
  de la API y se construyen desde esos DTOs.
- **Alternativa descartada.** Devolver entidades del dominio y serializarlas en la API: expone los
  objetos _State_ y obliga al adaptador a conocer detalles internos.
- **Consecuencia.** Hay una capa más de conversión; a cambio, los cambios internos del dominio no
  rompen el contrato HTTP.

## 9. Rutas `async def` sobre código síncrono

- **Contexto.** Starlette ejecuta las rutas síncronas en un grupo de hilos; la conexión SQLite y el
  contador de la unidad de trabajo se comparten.
- **Decisión.** Todas las rutas son `async def`: se ejecutan en el hilo del bucle de eventos, de modo
  que no hay acceso concurrente a la conexión.
- **Alternativa descartada.** Una conexión por hilo con bloqueos, o un pool: más complejidad para un
  proyecto académico.
- **Consecuencia.** Cada petición bloquea el bucle mientras se ejecuta (aceptable aquí, no para
  carga real). Si se necesitara concurrencia, habría que revisar esta decisión y la unidad de
  trabajo.

## 10. Frontend como cliente separado, con CORS y refresco periódico

- **Contexto.** Se necesitaba una interfaz visual interactiva sin degradar la arquitectura ni
  duplicar reglas de negocio.
- **Decisión.** Una aplicación React (Vite, JavaScript) en `frontend/`, que solo habla HTTP/JSON
  con la API de la Fase 7. El backend solo cambió en su adaptador: `CORSMiddleware` en
  `adapters/entrada/api/app.py`, con orígenes configurables (`SMART_DISPATCH_CORS`). En el
  cliente, `src/api/cliente.js` es el único que hace `fetch`; colores, etiquetas y botones salen de
  diccionarios (`src/dominio/presentacion.js`), no de `if`/`switch` por tipo; la API se inyecta
  por contexto de React. Los datos se refrescan cada 3 s y tras cada acción.
- **Alternativas descartadas.** HTML servido por FastAPI (mezcla cliente y servidor en el mismo
  proceso y oculta el modelo cliente-servidor); Streamlit (rápido, pero poco interactivo y
  ejecuta la vista en el servidor); WebSocket/SSE para tiempo real (más piezas para un proyecto
  académico; queda como mejora futura: un observador más del bus de eventos que empuje cambios).
- **Consecuencia.** `domain/` y `application/` no cambiaron. Hay que levantar dos procesos (API y
  Vite). El refresco por consulta periódica genera tráfico aunque no haya cambios, y los botones
  por estado son una pista de interfaz: la validez real de cada transición la decide el patrón
  State en el servidor (responde 409 si no aplica).

## Limitaciones conocidas (resumen)

- La unidad de trabajo en memoria no deshace nada (ver decisión 7).
- La concurrencia real no está soportada (decisión 9).
- El frontend refresca por consulta periódica, no por eventos empujados (decisión 10).
- Sin migraciones de esquema SQLite.
- Los umbrales de triaje son ilustrativos y **no** son criterio clínico.
- El envejecimiento de prioridad de la cola no está implementado.
- `reasignar_hospital` solo resuelve emergencias despachadas que quedaron sin destino; no cambia
  de hospital a una que ya lo tiene.
