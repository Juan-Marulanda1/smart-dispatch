# Decisiones de Arquitectura y Evolución del Sistema (Smart Dispatch)

Este documento detalla la evolución técnica del proyecto **Smart Dispatch** desde su prototipo inicial hasta la arquitectura actual, siguiendo el formato **Contexto (Versión Inicial) → Decisión y Mejora Implementada → Alternativa Descartada → Consecuencia**.

Los diagramas técnicos se encuentran en [uml.md](uml.md) y la bitácora de auditoría del desarrollo asistido por IA en [registro_cambios_ia.md](registro_cambios_ia.md).

---

## 0. Punto de Partida: Limitaciones de la Versión Inicial (Prototipo v0)

El proyecto partió de una implementación mínima funcional que demostraba los conceptos básicos de Arquitectura Hexagonal, pero presentaba severas limitaciones estructurales y operativas para un entorno realista de despacho médico:

1. **Acoplamiento en el Punto de Entrada y Estrategias:** `DespachoService` era invocado directamente sin un contrato formal de entrada y mantenía un diccionario estático interno (`{"ROJO": ..., "AMARILLO": ...}`), violando el principio Abierto/Cerrado (OCP) al requerir editar el servicio para incorporar nuevas gravedades (VERDE/NEGRO).
2. **Ciclo de Vida Incompleto (Solo 2 Estados):** Las ambulancias únicamente transitaban entre `DISPONIBLE` y `EN_CAMINO`, y las emergencias no tenían máquina de estados propia, omitiendo fases críticas como atención en escena, traslado, entrega en hospital, mantenimiento o cancelación.
3. **Ausencia de Gestión de Demanda (Sin Cola de Espera):** Cuando la flota estaba ocupada, el sistema lanzaba una excepción (`RuntimeError`) y descartaba la emergencia en lugar de encolarla por prioridad clínica y antigüedad.
4. **Triaje Manual Estático:** El sistema dependía exclusivamente de que el operador ingresara manualmente `"ROJO"` o `"AMARILLO"`, sin capacidad de evaluar signos vitales (respiración, frecuencia cardíaca, saturación de oxígeno, nivel de consciencia AVPU) mediante reglas clínicas.
5. **Inexistencia de Destinos Hospitalarios:** No existía el concepto de hospital receptor, capacidad de camas generales/UCI ni especialidades médicas (pediatría, trauma, general).
6. **Persistencia Volátil y Monousuario:** Toda la información residía en diccionarios en memoria RAM (`MemoriaRepositorioAdapter`), perdiéndose al cerrar la ejecución, y sin manejo de transacciones atómicas entre agregados.
7. **Interfaz Limitada a Consola:** La interacción ocurría únicamente mediante un script secuencial en `main.py`, sin API REST ni visualización geográfica en tiempo real.
8. **Eventos Basados en Cadenas de Texto (`str`):** El patrón Observer transmitía mensajes ya formateados, acoplando el dominio al texto de salida e impidiendo reacciones programáticas estructuradas.

---

## 1. Arquitectura Hexagonal Estricta (Puertos y Adaptadores)

- **Contexto.** En la versión inicial, `main.py` instanciaba e invocaba directamente `DespachoService`, y no existía una frontera formal para agregar una API REST o múltiples motores de persistencia sin afectar la lógica de negocio.
- **Decisión.** Se estableció una separación estricta en tres capas con dependencia unidireccional hacia el centro (`adapters → application → domain`):
  - `domain/`: Python puro sin dependencias de frameworks (`FastAPI`, `sqlite3`, `pydantic` ni `print`). Define entidades, value objects, máquinas de estado, estrategias, reglas de triaje, eventos y **puertos de salida** (`domain/puertos/salida.py`).
  - `application/`: Define explícitamente los **puertos de entrada** (`application/puertos/entrada.py` con casos de uso segregados bajo ISP) y orquesta los flujos mediante servicios e inyección de dependencias.
  - `adapters/`: Se divide en adaptadores de entrada (`adapters/entrada/api/`) y adaptadores de salida (`adapters/salida/persistencia/` y `notificacion/`). Esta regla se valida automáticamente mediante análisis AST en `tests/test_arquitectura.py`.
- **Alternativa descartada.** Arquitectura en capas tradicional (Controlador → Servicio → DAO concreto), la cual habría filtrado detalles de SQLite o HTTP hacia el núcleo.
- **Consecuencia.** La consola (`main.py`), la API REST (`FastAPI`) y la suite de 341 pruebas comparten exactamente el mismo núcleo (`bootstrap.py`). Cambiar de memoria a SQLite o de reloj real a reloj simulado requiere únicamente modificar variables de entorno.

## 2. Registro Dinámico de Estrategias en el Composition Root

- **Contexto.** En el prototipo inicial, `DespachoService` conocía e instanciaba las clases concretas de selección de ambulancia. Incorporar los niveles de triaje `VERDE` y `NEGRO` exigía modificar el código del servicio.
- **Decisión.** Se crearon los contenedores `RegistroEstrategiasDespacho` y `RegistroEstrategiasHospital` indexados por `Gravedad`, poblados exclusivamente en `bootstrap.py` e inyectados en los servicios. Además, se aplicó el patrón _Template Method_ en `EstrategiaDespacho` para compartir el filtrado de disponibilidad y cálculo de distancia Haversine.
- **Alternativa descartada.** Bloques `if/elif` o `match` por gravedad dentro de los servicios, o diccionarios globales estáticos.
- **Consecuencia.** Cumplimiento estricto del principio Open/Closed (OCP). Al añadir las estrategias `VERDE` y `NEGRO`, no se modificó ni una sola línea de `DespachoService`.

## 3. Máquinas de Estado Completas para Ambulancia y Emergencia (Patrón State)

- **Contexto.** El prototipo solo contemplaba `DISPONIBLE` y `EN_CAMINO`, permitiendo transiciones irreales (como volver a `DISPONIBLE` directamente desde `EN_CAMINO` sin atender al paciente).
- **Decisión.** Se implementaron dos máquinas de estado completas mediante el patrón **State**:
  - **Ambulancia (6 estados):** `DISPONIBLE` → `EN_CAMINO` → `EN_ESCENA` → `TRASLADANDO` → `EN_HOSPITAL` → `DISPONIBLE` (más `EN_MANTENIMIENTO`).
  - **Emergencia (6 estados):** `RECIBIDA` → `EN_ESPERA` / `ASIGNADA` → `ATENDIDA` → `CERRADA` (más `CANCELADA`).
    Cada estado concreto sobrescribe únicamente las transiciones válidas y rechaza las ilegales lanzando `TransicionInvalidaError` desde la clase base.
- **Alternativa descartada.** Validaciones basadas en condicionales anidados (`if estado == ...`) dentro de `CicloAmbulanciaService`.
- **Consecuencia.** Cero condicionales de estado en la capa de aplicación y trazabilidad determinista del ciclo operativo completo.

## 4. Cola de Espera Persistente con Política de Prioridad

- **Contexto.** En la versión v0, si no había ambulancias libres, el sistema fallaba con `RuntimeError` y la emergencia se perdía.
- **Decisión.** Las emergencias sin unidad disponible transicionan al estado `EN_ESPERA` dentro del repositorio (`listar_en_espera()`), ordenadas por `PoliticaPrioridadCola` (prioridad clínica por `Gravedad` y desempate por antigüedad). Al liberarse una unidad (`liberar` o `finalizar_mantenimiento`), `CicloAmbulanciaService` invoca `ProcesarColaUseCase` para asignar automáticamente la siguiente emergencia compatible.
- **Alternativa descartada.** Mantener una estructura `heapq` en memoria dentro del servicio, lo que duplicaría la fuente de verdad y perdería las emergencias pendientes al reiniciar el servidor con SQLite.
- **Consecuencia.** La cola de espera es persistente ante reinicios y una emergencia incompatible con las unidades libres (ej. requiere medicalizada y solo hay básica) no bloquea el despacho de otras emergencias compatibles en cola.

## 5. Motor de Triaje Automático (Chain of Responsibility)

- **Contexto.** El prototipo inicial obligaba a pasar manualmente la gravedad textual, sin validación clínica.
- **Decisión.** Se diseñó una cadena de responsabilidad (`domain/triaje/reglas.py`) compuesta por 8 reglas clínicas inspiradas en el protocolo START que evalúan `SignosVitales` (respiración, frecuencia cardíaca, SpO2 y nivel de consciencia AVPU) generando un `ResultadoTriaje` trazable (`gravedad`, `regla_aplicada`, `motivo`). `TriajeService` soporta tanto clasificación manual prioritaria como clasificación automática por signos vitales.
- **Alternativa descartada.** Una función monolítica con múltiples `if/elif` encadenados difícil de mantener y testear individualmente.
- **Consecuencia.** Cada regla clínica se prueba de forma aislada y el orden de evaluación se configura limpiamente en `bootstrap.construir_cadena_triaje()`.

## 6. Gestión Hospitalaria y Patrón Null Object para Triaje NEGRO

- **Contexto.** El sistema inicial despachaba la ambulancia pero no asignaba un hospital destino ni gestionaba disponibilidad de camas o especialidades.
- **Decisión.** Se incorporó la entidad `Hospital` (camas generales, camas UCI, ubicación y especialidades) junto con estrategias de selección (`HospitalMasCercanoConUCI`, `HospitalMasCercanoConCama`) y el patrón **Null Object** (`SinHospitalDestino`) para pacientes en triaje `NEGRO` (fallecidos/no trasladables), exponiendo `requiere_destino()` para distinguir "no aplica traslado" de "sin capacidad hospitalaria".
- **Alternativa descartada.** Condicionales `if gravedad == Gravedad.NEGRO` dispersos en `DespachoService` y `AsignadorHospital`.
- **Consecuencia.** El flujo de asignación trata de forma uniforme todas las gravedades y reserva atómicamente la cama hospitalaria durante el despacho.

## 7. Eventos de Dominio Tipados y Bus de Eventos Aislado (Observer)

- **Contexto.** En v0, `notificar(mensaje: str)` enviaba textos planos ya construidos desde el dominio, impidiendo que distintos observadores reaccionaran de forma diferenciada.
- **Decisión.** Se modelaron eventos de dominio inmutables (`AmbulanciaDespachada`, `TriajeRealizado`, `EmergenciaEnEspera`, `HospitalAsignado`, etc.) publicados a través de `BusEventos`. Cada adaptador de notificación traduce los eventos mediante diccionarios de formateadores, y `BusEventos` captura fallos individuales de observadores sin interrumpir la transacción principal.
- **Alternativa descartada.** Mantener cadenas de texto (`str`) desde el dominio o permitir que una excepción en un notificador aborte un despacho médico.
- **Consecuencia.** Desacoplamiento total entre reglas de negocio y canales de salida (`HospitalNotificadorAdapter` solo reporta asignaciones de hospital, mientras `AuditoriaLogAdapter` registra la trazabilidad completa).

## 8. Persistencia Dual (Memoria / SQLite) y Unidad de Trabajo Atómica

- **Contexto.** Se requería demostrar el Principio de Sustitución de Liskov (LSP) e Inversión de Dependencias (DIP) mediante persistencia real en disco, garantizando consistencia al modificar simultáneamente ambulancia, emergencia y hospital.
- **Decisión.** Se implementó `sqlite3` con SQL explícito y mapeadores dedicados en `adapters/salida/persistencia/sqlite/`, junto con el puerto `UnidadDeTrabajoPort` (`with uow:`) que asegura transacciones ACID re-entrantes en SQLite. Ambos adaptadores (Memoria y SQLite) superan exactamente la misma suite de 34 pruebas de contrato.
- **Alternativa descartada.** Usar un ORM pesado como SQLAlchemy, que tiende a filtrar decoradores y modelos de base de datos hacia las entidades del dominio.
- **Consecuencia.** Integridad referencial garantizada ante fallos intermedios (validada con pruebas de rollback) y cero dependencias externas adicionales para persistencia.

## 9. API REST (FastAPI), Reloj Simulado y Cliente Web (React)

- **Contexto.** Para operar y demostrar el sistema de forma interactiva en tiempo real, era necesario exponer casos de uso vía HTTP y visualizar el movimiento de unidades sobre un mapa.
- **Decisión.**
  - **API REST (`adapters/entrada/api/`):** Endpoints documentados con Swagger/OpenAPI, modelos Pydantic aislados en el adaptador y traducción centralizada de excepciones de dominio a códigos HTTP (`404`, `409`, `422`).
  - **Simulación Determinista:** Se introdujo `RelojAvanzablePort` (`RelojSimuladoAdapter`) y `SimulacionService` para avanzar el tiempo por ticks controlados, desplazando ambulancias geográficamente y encadenando transiciones de estado automáticamente.
  - **Frontend (`frontend/`):** Aplicación SPA en React + Vite + Leaflet desacoplada vía HTTP/CORS, replicando la filosofía sin `switch` mediante diccionarios de presentación.
- **Alternativa descartada.** Plantillas HTML renderizadas en el servidor (acoplan vista y backend) o hilos en segundo plano no deterministas que complican las pruebas automatizadas.
- **Consecuencia.** Sistema completo cliente-servidor verificable tanto mediante interfaz gráfica interactiva como mediante 341 pruebas automatizadas de backend y 28 de frontend.

---

## Limitaciones Conocidas

- **Rollback en memoria:** `UnidadDeTrabajoMemoria` es un _no-op_; la atomicidad transaccional completa opera sobre el adaptador SQLite.
- **Concurrencia HTTP:** Las rutas de FastAPI se ejecutan como `async def` sobre el bucle de eventos principal para serializar el acceso a la conexión SQLite compartida sin bloqueos complejos.
- **Actualización en Frontend:** El cliente web sincroniza el estado mediante _polling_ periódico cada 3 segundos y tras cada acción del usuario, en lugar de WebSockets/SSE.
- **Criterio Clínico:** Los umbrales de signos vitales en `domain/triaje/reglas.py` tienen fines estrictamente académicos e ilustrativos.
