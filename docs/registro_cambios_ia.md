# Bitácora de Desarrollo y Auditoría Crítica de IA — Smart Dispatch

**Asignatura:** IS294 — Arquitectura Cliente Servidor (Universidad Tecnológica de Pereira)  
**Docente:** Ing. Oscar Andrés Sierra Jaramillo  
**Proyecto:** Motor de Triaje y Despacho de Emergencias Médicas (_Smart Dispatch_)

---

## Resumen Ejecutivo de la Auditoría

Durante la construcción de **Smart Dispatch**, la Inteligencia Artificial fue utilizada exclusivamente como asistente de aceleración y par programador bajo supervisión arquitectónica estricta del equipo. El desarrollo evolucionó desde un prototipo inicial minimalista (v0) hasta un sistema Cliente-Servidor completo con Arquitectura Hexagonal, persistencia transaccional en SQLite, API REST en FastAPI y cliente web en React.

A lo largo de las iteraciones, el equipo **auditó, rechazó y refactorizó activamente** propuestas de la IA que comprometían la pureza del dominio, introducían acoplamientos innecesarios, violaban principios SOLID o incumplían los criterios de diseño acordados.

---

## Registro Cronológico por Fases y Auditoría del Equipo

### Fase 0 — Inicialización y Línea Base (Prototipo v0)

- **Prompt utilizado:** _"Analiza la estructura base del proyecto Smart Dispatch, inicializa el repositorio Git con el estado inicial del prototipo y configura el entorno de pruebas con pytest."_
- **Propuesta inicial de la IA:** Creó la estructura base de configuración (`.gitignore`, `requirements.txt`, `pytest.ini`) y dejó un commit inicial (`fase 0: estado inicial`) sobre el prototipo básico que solo contaba con 2 estados (`DISPONIBLE`, `EN_CAMINO`), triaje manual (`ROJO`/`AMARILLO`), notificaciones por `str` y persistencia en memoria.
- **Auditoría y corrección del equipo:**
  - _Revisión:_ El equipo verificó que el punto de partida reflejara fielmente el prototipo simple antes de iniciar la refactorización profunda, pero identificó que el código base carecía de puertos de entrada explícitos, manejo de cola de espera, hospitales y persistencia real.
  - _Acción:_ Se definió un plan incremental de 10 fases exigiendo validación automática de fronteras arquitectónicas desde la primera iteración.

---

### Fase 1 — Refactorización Base hacia Arquitectura Hexagonal Estricta

- **Prompt utilizado:** _"Refactoriza el prototipo hacia Arquitectura Hexagonal estricta: separa domain, application y adapters, crea Value Objects con cálculo de distancia Haversine, eventos tipados y puertos de entrada/salida."_
- **Propuesta inicial de la IA:** La IA propuso mantener alias de compatibilidad con las clases viejas (`RepositorioFlotaPort`), usar un `Enum` temporal (`EstadoResultado`) para simular respuestas de despacho y permitir que `AuditoriaLogAdapter` importara directamente variables internas de `HospitalNotificadorAdapter` para reutilizar textos.
- **Auditoría y corrección del equipo:**
  - _Hallazgo 1 (Acoplamiento entre adaptadores):_ El equipo rechazó que un adaptador de salida importara código privado de otro adaptador, ya que viola el principio de Responsabilidad Única (SRP) y dificulta eliminar o sustituir notificadores independientemente.
  - _Hallazgo 2 (Código muerto / Alias innecesarios):_ Se ordenó eliminar los alias heredados del prototipo v0 y renombrar limpiamente hacia `RepositorioAmbulanciasPort` y puertos segregados en `application/puertos/entrada.py`.
  - _Aporte del equipo:_ Se exigió añadir verificación estática por AST (`tests/test_arquitectura.py`) para garantizar que `domain/` jamás importe librerías externas ni capas superiores.

---

### Fase 2 — Ciclo de Vida Completo (Patrón State en Ambulancia y Emergencia)

- **Prompt utilizado:** _"Implementa las máquinas de estado completas mediante el patrón State para Ambulancia (DISPONIBLE, EN_CAMINO, EN_ESCENA, TRASLADANDO, EN_HOSPITAL, EN_MANTENIMIENTO) y Emergencia (RECIBIDA, EN_ESPERA, ASIGNADA, ATENDIDA, CERRADA, CANCELADA)."_
- **Propuesta inicial de la IA:** Inicialmente la IA mantuvo una transición directa `EN_CAMINO -> DISPONIBLE` heredada del prototipo simple y sugirió publicar simultáneamente `AmbulanciaDespachada` y `EstadoAmbulanciaCambiado` en el mismo paso.
- **Auditoría y corrección del equipo:**
  - _Hallazgo 1 (Inconsistencia operativa):_ El equipo detectó que permitir pasar de `EN_CAMINO` directamente a `DISPONIBLE` rompía el flujo médico real (una ambulancia en ruta debe llegar a escena o cancelar la emergencia formalmente). Se ordenó eliminar dicha transición inválida.
  - _Hallazgo 2 (Duplicidad de eventos):_ Se corrigió la emisión doble de eventos durante el despacho para mantener un historial de auditoría limpio y semánticamente preciso, y se extrajeron los formateadores de texto a `adapters/salida/notificacion/formateadores.py`.

---

### Fase 3 — Cola de Espera por Prioridad Clínica

- **Prompt utilizado:** _"Elimina el fallo por RuntimeError cuando no hay unidades libres. Implementa una cola de espera persistente ordenada por gravedad y antigüedad que se procese automáticamente al liberar una ambulancia."_
- **Propuesta inicial de la IA:** La IA sugirió inicialmente mantener una cola en memoria (`heapq`) dentro de `DespachoService` y conservar el evento `SinUnidadesDisponibles` junto con `EmergenciaEnEspera`.
- **Auditoría y corrección del equipo:**
  - _Hallazgo 1 (Doble fuente de verdad):_ El equipo rechazó la cola en memoria (`heapq`) porque al migrar a base de datos SQLite en fases posteriores los pacientes en espera se perderían al reiniciar el servicio. Se instruyó que la cola sea una consulta sobre emergencias en estado `EN_ESPERA` en el repositorio (`listar_en_espera()`), ordenada por `PoliticaPrioridadCola`.
  - _Hallazgo 2 (Redundancia en Observer):_ Se aprobó la eliminación de `SinUnidadesDisponibles` en favor de `EmergenciaEnEspera(posicion_en_cola)` y se verificó mediante un doble de prueba (`EstrategiaSoloMedicalizada`) que una emergencia de alta prioridad sin unidad compatible no bloquee el avance de otras emergencias en la cola.

---

### Fase 4 — Motor de Triaje Automático (Chain of Responsibility) + VERDE / NEGRO

- **Prompt utilizado:** _"Implementa evaluación clínica automática mediante Chain of Responsibility usando SignosVitales (respiración, FC, SpO2, AVPU) y añade las estrategias de despacho para códigos VERDE y NEGRO sin modificar el flujo central."_
- **Propuesta inicial de la IA:** La IA propuso evaluar los signos vitales mediante un método con condicionales `if/elif` dentro de `TriajeService` y sugería validar el triaje `NEGRO` con un condicional explícito en el despacho.
- **Auditoría y corrección del equipo:**
  - _Hallazgo 1 (Violación de OCP en Triaje):_ El equipo rechazó los condicionales en el servicio y exigió implementar una cadena de responsabilidad pura (`domain/triaje/reglas.py`) con 8 reglas independientes ensambladas en `bootstrap.py`.
  - _Hallazgo 2 (Validación de extensibilidad):_ El equipo auditó el `git diff` de `domain/estrategias/despacho.py` al agregar `EstrategiaCodigoVerde` y `EstrategiaCodigoNegro`, comprobando que solo se añadieron clases nuevas (0 líneas modificadas en las estrategias previas) y se registraron en `bootstrap.py`.

---

### Fase 5 — Gestión Hospitalaria y Patrón Null Object

- **Prompt utilizado:** _"Añade la entidad Hospital con camas generales, UCI y especialidades. Implementa estrategias de selección de hospital destino y manejo para pacientes en código NEGRO que no requieren traslado."_
- **Propuesta inicial de la IA:** En su primer borrador, la IA utilizó `if emergencia.gravedad == Gravedad.NEGRO:` dentro de `AsignadorHospital` para saltarse la búsqueda de hospital, y permitía liberar camas indefinidamente superando la capacidad física del hospital. Además, dejó un `elif` dentro de `AsignadorHospital.anunciar`.
- **Auditoría y corrección del equipo:**
  - _Hallazgo 1 (Violación de polimorfismo):_ El equipo rechazó el `if gravedad == NEGRO` y exigió aplicar el patrón **Null Object** mediante la clase `SinHospitalDestino` con el método `requiere_destino() -> False`.
  - _Hallazgo 2 (Invariante de dominio):_ Se añadieron los atributos `capacidad_camas` y `capacidad_uci` en `Hospital` para impedir que un alta médica genere camas por encima de la capacidad instalada, y se refactorizó `AsignadorHospital` para eliminar ramas `elif`.
  - _Hallazgo 3 (Ruido en notificaciones):_ El equipo ajustó `HospitalNotificadorAdapter` para que escuche únicamente eventos de asignación hospitalaria (`HospitalAsignado`), dejando el registro integral al adaptador de auditoría.

---

### Fase 6 — Persistencia Real en SQLite y Unidad de Trabajo (DIP / LSP)

- **Prompt utilizado:** _"Implementa persistencia en SQLite cumpliendo exactamente los mismos puertos de repositorio que memoria, garantizando atomicidad transaccional al despachar ambulancia, emergencia y hospital."_
- **Propuesta inicial de la IA:** La IA propuso inicialmente usar `INSERT OR REPLACE` en SQLite y calcular nuevos IDs mediante `SELECT MAX(id) + 1`, además de ejecutar `commit()` individual dentro de cada repositorio.
- **Auditoría y corrección del equipo:**
  - _Hallazgo 1 (Inconsistencia transaccional):_ El equipo detectó que hacer `commit()` por repositorio rompía la atomicidad: si fallaba la reserva de cama en el hospital, la ambulancia quedaba ocupada en base de datos. Se exigió implementar `UnidadDeTrabajoPort` (`with uow:`) con transacciones explícitas `BEGIN/COMMIT/ROLLBACK` re-entrantes.
  - _Hallazgo 2 (Violación de LSP en pruebas de contrato):_ `INSERT OR REPLACE` alteraba el orden de inserción (`rowid`) y `MAX(id)+1` repetía identificadores si se pedían dos consecutivos antes de guardar, haciendo fallar las pruebas de contrato compartidas con memoria. El equipo corrigió esto usando `ON CONFLICT DO UPDATE` y una tabla dedicada `contadores`.

---

### Fase 7 — API REST con FastAPI (Adaptador Primario HTTP)

- **Prompt utilizado:** _"Crea un adaptador primario REST con FastAPI exponiendo todos los casos de uso, documentación OpenAPI/Swagger y manejo uniforme de errores de dominio."_
- **Propuesta inicial de la IA:** La IA intentó exponer directamente las entidades del dominio (`Ambulancia`, `Emergencia`) en las respuestas JSON de FastAPI, filtrando los objetos internos del patrón `State` y los valores numéricos de los `Enum`.
- **Auditoría y corrección del equipo:**
  - _Hallazgo (Filtración del dominio hacia la capa HTTP):_ El equipo rechazó devolver entidades de dominio en la API. Se crearon DTOs de lectura (`EmergenciaDTO`, `AmbulanciaDTO`, `HospitalDTO`) en `application/puertos/entrada.py` y esquemas Pydantic aislados exclusivamente en `adapters/entrada/api/`, junto con un manejador centralizado de excepciones (`manejo_errores.py`) que traduce errores de dominio a códigos HTTP `404`, `409` y `422`.

---

### Fase 8 — Documentación Técnica, Diagramas UML y Control de Calidad

- **Prompt utilizado:** _"Genera los diagramas UML en Mermaid fieles al código real, actualiza la documentación arquitectónica y verifica que ningún archivo supere las 200 líneas ni viole reglas SOLID."_
- **Propuesta inicial de la IA:** Generó la documentación inicial, pero `bootstrap.py` (219 líneas) y `esquemas.py` (251 líneas) excedían el límite de cohesión y tamaño definido por el equipo, y algunos archivos de prueba presentaban codificación UTF-8 con BOM.
- **Auditoría y corrección del equipo:**
  - _Refactorización modular:_ El equipo dividió `bootstrap.py` extrayendo `fabricas_persistencia.py` y separó `esquemas.py` en peticiones (`esquemas.py`) y respuestas (`respuestas.py`). También se limpiaron los encabezados BOM y se validó una cobertura del 99% en `domain/` y `application/`.

---

### Fase 9 — Cliente Web Interactivo (React + Vite + Leaflet)

- **Prompt utilizado:** _"Desarrolla un cliente web en React y JavaScript conectado a la API REST mediante CORS para visualizar en un mapa las ambulancias, hospitales y cola de emergencias."_
- **Propuesta inicial de la IA:** En un primer borrador del frontend, la IA escribió llamadas `fetch()` directamente dentro de los componentes visuales (`FormularioEmergencia.jsx`, `PanelAmbulancias.jsx`) y utilizó condicionales `switch` para decidir colores y botones según el estado de la ambulancia.
- **Auditoría y corrección del equipo:**
  - _Hallazgo (Acoplamiento en UI y violación de OCP en frontend):_ El equipo aplicó los mismos principios arquitectónicos del backend al cliente web: centralizó todas las peticiones HTTP en `src/api/cliente.js` inyectado por contexto de React, reemplazó los `switch` por diccionarios declarativos en `src/dominio/presentacion.js` y añadió una prueba automatizada (`frontend/tests/arquitectura.test.js`) que prohíbe `fetch` o `switch` dentro de los componentes visuales.

---

### Fase 10 — Simulación en Tiempo Real (Reloj Simulado y Desplazamiento)

- **Prompt utilizado:** _"Elimina la necesidad de avanzar estados manualmente durante la demo: implementa un reloj simulado y movimiento automático de las ambulancias hacia el paciente y el hospital destino."_
- **Propuesta inicial de la IA:** La IA propuso crear un hilo en segundo plano (`threading.Thread`) con `time.sleep()` dentro del servidor FastAPI para mover las ambulancias automáticamente.
- **Auditoría y corrección del equipo:**
  - _Hallazgo (Riesgo de condiciones de carrera y no determinismo):_ El equipo rechazó el uso de hilos en segundo plano porque introducía condiciones de carrera sobre la conexión SQLite compartida y hacía impredecibles las pruebas automatizadas.
  - _Solución aprobada:_ Se diseñó una simulación determinista controlada por _ticks_ (`POST /simulacion/avanzar`), introduciendo el puerto `RelojAvanzablePort` (`RelojSimuladoAdapter`) y `SimulacionService`, que reutiliza `CicloAmbulanciaService` para encadenar estados y despachar automáticamente la cola de espera. En el mapa del frontend se añadió desplazamiento lateral (`huecosJuntoAHospital`) para evitar que los iconos de ambulancia oculten el marcador del hospital.

---

## Tabla Resumen de Decisiones Rechazadas / Corregidas por el Equipo

| Fase        | Propuesta Original de la IA                                                | Problema Detectado en Auditoría                                | Solución Implementada por el Equipo                                         |
| :---------- | :------------------------------------------------------------------------- | :------------------------------------------------------------- | :-------------------------------------------------------------------------- |
| **Fase 1**  | Importar formateadores privados entre adaptadores de notificación.         | Acoplamiento cruzado entre adaptadores de salida.              | Extracción a módulo compartido `formateadores.py`.                          |
| **Fase 2**  | Permitir transición `EN_CAMINO -> DISPONIBLE` y emitir eventos duplicados. | Inconsistencia en el ciclo médico y ruido en auditoría.        | Eliminación de transición inválida y unificación de eventos.                |
| **Fase 3**  | Cola de espera en memoria (`heapq`) dentro del servicio.                   | Pérdida de pacientes en espera al reiniciar con SQLite.        | Consulta sobre estado `EN_ESPERA` en repositorio + `PoliticaPrioridadCola`. |
| **Fase 4**  | Evaluar signos vitales con `if/elif` en `TriajeService`.                   | Violación de OCP y dificultad para probar reglas aisladas.     | Patrón _Chain of Responsibility_ con 8 reglas en `domain/triaje/reglas.py`. |
| **Fase 5**  | Validar `if gravedad == NEGRO` en `AsignadorHospital`.                     | Violación de polimorfismo y acoplamiento a un caso especial.   | Patrón _Null Object_ (`SinHospitalDestino.requiere_destino()`).             |
| **Fase 6**  | `commit()` por repositorio e `INSERT OR REPLACE` en SQLite.                | Fallos parciales sin rollback y ruptura de orden en tests LSP. | `UnidadDeTrabajoPort` transaccional + `ON CONFLICT DO UPDATE`.              |
| **Fase 7**  | Serializar entidades de dominio directamente en FastAPI.                   | Exposición de objetos internos `State` en la capa HTTP.        | DTOs en puertos de entrada + esquemas Pydantic aislados en API.             |
| **Fase 9**  | Llamadas `fetch()` y `switch` dentro de componentes React.                 | Mezcla de transporte HTTP y lógica de presentación en vistas.  | Cliente HTTP centralizado + diccionarios + test de arquitectura JS.         |
| **Fase 10** | Hilos en segundo plano (`threading`) para mover ambulancias.               | Condiciones de carrera en SQLite y tests no deterministas.     | Reloj simulado determinista por _ticks_ (`RelojAvanzablePort`).             |
