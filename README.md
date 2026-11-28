# Smart Dispatch — Motor de triaje y despacho de emergencias médicas

Proyecto Final 1 — Arquitectura Cliente-Servidor (UTP).
Motor de triaje y despacho de ambulancias en **Python 3.11+** con **Arquitectura Hexagonal
(Puertos y Adaptadores)**, principios **SOLID** y patrones **GoF**.

> **Aviso.** Los umbrales de triaje (saturación, frecuencia cardiaca, etc.) son **ilustrativos y
> académicos**, inspirados en el método START. **No son criterio clínico** y no deben usarse para
> decisiones médicas reales. Los hospitales y las coordenadas de los datos iniciales son ficticios.

## Qué hace

1. **Clasifica** al paciente: gravedad manual del operador o triaje automático por signos vitales
   (cadena de 8 reglas; el resultado explica qué regla respondió y por qué).
2. **Despacha** la mejor ambulancia (por tipo y distancia real con Haversine) y **reserva cama** en
   el hospital adecuado (UCI para ROJO, especialidad si se pide, sin traslado para NEGRO).
3. Si **no hay unidades**, la emergencia queda en una **cola de prioridad** y se asigna sola cuando
   una ambulancia se libera.
4. Sigue el **ciclo de vida** completo de ambulancia y emergencia (máquinas de estados).
5. Persiste en **memoria o SQLite** (se elige con una variable de entorno) y se usa por **consola**
   o por **API REST**.

## Instalación

Requiere Python 3.11 o superior. Desde esta carpeta (`smart_dispatch_project/`):

```bash
pip install -r requirements.txt
```

## Cómo ejecutarlo

Todos los comandos se ejecutan desde `smart_dispatch_project/`.

### Demo por consola

```bash
python main.py
```

Reproduce un escenario: ROJO que va a un hospital con UCI aunque no sea el más cercano, un caso
pediátrico, un paro (NEGRO) sin traslado, el ciclo completo de una ambulancia y el alta de un
paciente.

### API REST

```bash
uvicorn adapters.entrada.api.app:app --reload
```

- Swagger (descripciones y ejemplos): <http://127.0.0.1:8000/docs>
- Salud: <http://127.0.0.1:8000/salud>

Los observadores de consola (hospital y auditoría) también se ven en la terminal de uvicorn.

### Frontend web (React)

Es un cliente separado que solo consume la API. Requiere Node 18 o superior y la API corriendo.

```bash
# terminal 1 (raíz del proyecto)
uvicorn adapters.entrada.api.app:app --reload

# terminal 2
cd frontend
npm install
npm run dev        # http://localhost:5173
npm test           # tests del frontend (Vitest)
```

| Variable              | Dónde           | Para qué                                                                    | Por defecto                                   |
| --------------------- | --------------- | --------------------------------------------------------------------------- | --------------------------------------------- |
| `SMART_DISPATCH_CORS` | API             | Orígenes que pueden llamar a la API desde el navegador (separados por coma) | `http://localhost:5173,http://127.0.0.1:5173` |
| `VITE_API_URL`        | `frontend/.env` | URL de la API (ver `frontend/.env.example`)                                 | `http://localhost:8000`                       |

Pantallas: mapa en vivo de Pereira (ambulancias por estado, emergencias por gravedad y
hospitales; un clic en el mapa toma la ubicación), registro de emergencias con gravedad manual o
signos vitales (con vista previa del triaje), cola de pendientes, transiciones de cada
ambulancia, detalle de la emergencia (cancelar y buscar hospital) y capacidad de los hospitales
con altas. Se refresca cada 3 s. Toda regla de negocio la decide el servidor: si una acción no
es válida, la interfaz muestra el `detalle` del 409.

Demo sugerida: registrar 7 emergencias (se ocupa la flota); la 8.ª queda en la cola; llevar una
ambulancia a escena y liberarla: la pendiente se asigna sola.

### Tests

```bash
pytest -q
pytest --cov=domain --cov=application      # cobertura de las dos capas del núcleo
```

Incluyen tests unitarios, **tests de contrato** (la misma batería contra memoria y SQLite),
tests de integración, tests de la API y un **test de arquitectura** que verifica las reglas de
dependencia sobre el código fuente.

### Cambiar la persistencia

| Variable                      | Valores                 | Por defecto         |
| ----------------------------- | ----------------------- | ------------------- |
| `SMART_DISPATCH_PERSISTENCIA` | `memoria`, `sqlite`     | `memoria`           |
| `SMART_DISPATCH_DB`           | ruta del archivo SQLite | `smart_dispatch.db` |

```bash
# bash / Git Bash
SMART_DISPATCH_PERSISTENCIA=sqlite python main.py
SMART_DISPATCH_PERSISTENCIA=sqlite uvicorn adapters.entrada.api.app:app
```

```powershell
# PowerShell
$env:SMART_DISPATCH_PERSISTENCIA = "sqlite"
python main.py
```

Si la base está vacía se siembra con la flota y los hospitales de `datos_iniciales.py`. No se toca
ni una línea de `domain/` ni de `application/` para cambiar de almacenamiento.

## Ejemplos con `curl`

```bash
# Registrar una emergencia con gravedad manual (201 si queda asignada, 202 si queda en espera)
curl -X POST http://127.0.0.1:8000/emergencias -H "Content-Type: application/json" \
  -d '{"paciente":"Carlos Pérez","latitud":4.836,"longitud":-75.679,"gravedad":"ROJO"}'

# Registrar solo con signos vitales (triaje automático) y especialidad
curl -X POST http://127.0.0.1:8000/emergencias -H "Content-Type: application/json" \
  -d '{"paciente":"Ana Gómez","latitud":4.807,"longitud":-75.708,"especialidad":"PEDIATRIA",
       "signos_vitales":{"respira":true,"frecuencia_cardiaca":80,"saturacion_o2":97,
                         "nivel_consciencia":"ALERTA","puede_caminar":false}}'

# Previsualizar el triaje sin registrar nada
curl -X POST http://127.0.0.1:8000/triaje/evaluar -H "Content-Type: application/json" \
  -d '{"respira":true,"frecuencia_cardiaca":90,"saturacion_o2":85,"nivel_consciencia":"ALERTA"}'

# Cola de pendientes, ambulancias disponibles y hospitales
curl http://127.0.0.1:8000/emergencias/pendientes
curl "http://127.0.0.1:8000/ambulancias?estado=DISPONIBLE"
curl http://127.0.0.1:8000/hospitales

# Ciclo de una ambulancia (cada paso responde 200, o 409 si está fuera de orden)
curl -X POST http://127.0.0.1:8000/ambulancias/AMB-02/llegada-escena
curl -X POST http://127.0.0.1:8000/ambulancias/AMB-02/traslado
curl -X POST http://127.0.0.1:8000/ambulancias/AMB-02/llegada-hospital
curl -X POST http://127.0.0.1:8000/ambulancias/AMB-02/liberar

# Alta de un paciente (devuelve una cama UCI) y cancelación
curl -X POST http://127.0.0.1:8000/hospitales/HOS-02/alta-paciente \
  -H "Content-Type: application/json" -d '{"requiere_uci":true}'
curl -X POST http://127.0.0.1:8000/emergencias/EMG-0001/cancelar
```

Errores: todos tienen el cuerpo `{"error": "<tipo>", "detalle": "<mensaje>"}` con `404` (no
encontrado), `409` (transición no permitida) o `422` (datos inválidos).

## Estructura (arquitectura hexagonal)

```text
smart_dispatch_project/
├── main.py                  # adaptador primario de consola
├── bootstrap.py             # composition root: arma todo por inyección
├── fabricas_persistencia.py # repositorios memoria / SQLite (parte del composition root)
├── datos_iniciales.py       # flota y hospitales semilla (ficticios)
├── domain/                  # Python puro: sin FastAPI, sqlite3, pydantic ni print
│   ├── value_objects.py, errores.py, eventos.py
│   ├── entidades/ (ambulancia, emergencia, hospital)
│   ├── estados/   (State de ambulancia y emergencia)
│   ├── estrategias/ (despacho, seleccion_hospital)
│   ├── triaje/    (cadena de reglas)
│   ├── politicas/ (prioridad de la cola)
│   └── puertos/salida.py        # repositorios, observador, reloj, unidad de trabajo
├── application/             # casos de uso: solo depende de domain
│   ├── puertos/entrada.py       # casos de uso (interfaces), comandos y DTOs
│   ├── despacho_service.py, ciclo_ambulancia_service.py, hospital_service.py
│   ├── consultas_service.py, triaje_service.py, asignador_hospital.py
│   └── registros.py, bus_eventos.py
├── adapters/
│   ├── entrada/api/         # FastAPI: rutas, esquemas pydantic, manejo de errores
│   └── salida/              # persistencia (memoria, sqlite), notificacion, reloj
├── tests/                   # unit, contrato, integracion, api y test de arquitectura
└── docs/                    # uml.md, decisiones_arquitectura.md, registro_cambios_ia.md
```

Regla de dependencias: `adapters → application → domain`, nunca al revés. Solo `bootstrap.py`
conoce las clases concretas. Diagramas en [docs/uml.md](docs/uml.md) y justificación de las
decisiones en [docs/decisiones_arquitectura.md](docs/decisiones_arquitectura.md).

## Patrones aplicados: problema que resuelve y dónde está

| Patrón                      | Problema concreto que resuelve                                                                                             | Archivo                                                                                                                                                    |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Strategy**                | Cada gravedad elige ambulancia (y hospital) de forma distinta sin `if` por gravedad en el servicio                         | [domain/estrategias/despacho.py](domain/estrategias/despacho.py), [domain/estrategias/seleccion_hospital.py](domain/estrategias/seleccion_hospital.py)     |
| **Template Method**         | El algoritmo de selección (filtrar por tipo, respaldo, más cercana) es el mismo; las gravedades solo declaran preferencias | `EstrategiaDespacho.seleccionar_unidad` en [domain/estrategias/despacho.py](domain/estrategias/despacho.py)                                                |
| **State**                   | Impedir transiciones inválidas (cerrar lo no atendido, liberar una ambulancia disponible) sin `if estado == ...`           | [domain/estados/estados_ambulancia.py](domain/estados/estados_ambulancia.py), [domain/estados/estados_emergencia.py](domain/estados/estados_emergencia.py) |
| **Observer**                | Los casos de uso publican hechos sin saber quién los consume; un observador que falla no rompe a los demás                 | [application/bus_eventos.py](application/bus_eventos.py), [domain/puertos/salida.py](domain/puertos/salida.py)                                             |
| **Chain of Responsibility** | Criterios clínicos de triaje cuyo orden importa, sin un `if/elif` gigante; agregar una regla no toca las otras             | [domain/triaje/reglas.py](domain/triaje/reglas.py)                                                                                                         |
| **Factory / Registry**      | El servicio no conoce clases concretas: agregar una gravedad es una clase y una línea en `bootstrap.py` (OCP)              | [application/registros.py](application/registros.py), [bootstrap.py](bootstrap.py)                                                                         |
| **Null Object**             | El paciente NEGRO no se traslada: una estrategia que "no hace nada" evita `if gravedad == NEGRO`                           | `SinHospitalDestino` en [domain/estrategias/seleccion_hospital.py](domain/estrategias/seleccion_hospital.py)                                               |

Otros patrones de arquitectura usados (no GoF): **Repository** (puertos de repositorio con
adaptadores de memoria y SQLite), **Unit of Work** ([adapters/salida/persistencia/sqlite/unidad_de_trabajo.py](adapters/salida/persistencia/sqlite/unidad_de_trabajo.py))
y **Composition Root** ([bootstrap.py](bootstrap.py)).

## Principios SOLID, dónde se ven

- **S** — un servicio por familia de casos de uso (despacho, ciclo, hospital, consultas, triaje).
- **O** — VERDE y NEGRO se añadieron sin modificar el servicio ni las estrategias existentes.
- **L** — los repositorios de memoria y SQLite pasan la misma batería de tests de contrato.
- **I** — casos de uso separados por interfaz (`RegistrarEmergenciaUseCase`, `CicloAmbulanciaUseCase`, ...).
- **D** — los servicios reciben puertos por constructor; solo `bootstrap.py` construye objetos concretos.

## Documentación y trazabilidad

- [docs/uml.md](docs/uml.md) — diagramas de clases, estados y secuencia (Mermaid).
- [docs/decisiones_arquitectura.md](docs/decisiones_arquitectura.md) — decisiones y limitaciones conocidas.
- [docs/registro_cambios_ia.md](docs/registro_cambios_ia.md) — registro de lo generado con IA por fase;
  la sección "Auditoría del equipo" de cada fase la completan los estudiantes.
- [PLAN_IMPLEMENTACION.md](PLAN_IMPLEMENTACION.md) y [CLAUDE.md](CLAUDE.md) — plan por fases y reglas del proyecto.
