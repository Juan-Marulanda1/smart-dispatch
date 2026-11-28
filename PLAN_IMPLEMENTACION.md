# Plan de implementación — Smart Dispatch v2

> **Para Claude Code:** lee primero `CLAUDE.md`. Ejecuta **una fase a la vez**, en orden. Al
> cerrar cada fase cumple la checklist de `CLAUDE.md` y **detente** para que el equipo revise
> antes de seguir. Si algo de este plan contradice las reglas de arquitectura de `CLAUDE.md`,
> mandan las reglas: avísalo en vez de improvisar.

## 0. Contexto

Hoy el sistema tiene: `Emergencia` y `Ambulancia` (dataclasses), State con 2 estados, Strategy
con 2 estrategias casi idénticas, Observer que envía strings, un repositorio en memoria y un
`main.py` de consola. Defectos que este plan corrige:

| # | Defecto actual | Dónde |
|---|---|---|
| D1 | No hay puerto de entrada; `main.py` usa `DespachoService` directamente | `main.py` |
| D2 | Las estrategias están escritas dentro del servicio → rompe OCP | `application/despacho_service.py` |
| D3 | `EstrategiaCodigoRojo` y `EstrategiaCodigoAmarillo` duplican código | `domain/strategies.py` |
| D4 | Distancia 1D sin sentido (`abs(a - b)`) | `domain/strategies.py` |
| D5 | Strings mágicos: `"ROJO"`, `"BASICA"`, `nombre() == "DISPONIBLE"` | varios |
| D6 | Observer recibe `str` en lugar de eventos tipados | `domain/ports.py` |
| D7 | Sin unidades disponibles → `RuntimeError` y la emergencia se pierde | `despacho_service.py` |
| D8 | El repositorio no tiene búsqueda por id | `adapters/memoria_repositorio.py` |
| D9 | Sin tests | — |

Alcance acordado: corrección base + tests, ciclo de vida con State, cola de prioridad, triaje
con Chain of Responsibility, niveles VERDE/NEGRO, hospitales, SQLite, API REST y actualización
de la documentación. **Fuera de alcance por ahora:** cliente web, mapa y WebSocket.

**Orden de las fases.** Primero se construye todo el núcleo (dominio y aplicación) y después los
adaptadores (SQLite, API). Así la API se escribe una sola vez sobre el modelo final y no hay que
rehacer endpoints.

| Fase | Contenido | Puntos del equipo |
|---|---|---|
| 0 | Preparación del repo | — |
| 1 | Corrección base + tests | 1, J |
| 2 | Ciclo de vida completo (State) | C, 3 |
| 3 | Cola de prioridad | D, 3 |
| 4 | Triaje automático (Chain of Responsibility) + VERDE/NEGRO | E, G, 4 |
| 5 | Hospitales y selección de destino | F, 4 |
| 6 | Persistencia SQLite | B, 2 |
| 7 | API REST (FastAPI) | A, 2 |
| 8 | Documentación, UML y limpieza | 6 |

---

## Estructura objetivo (al final de la Fase 9)

```
smart_dispatch_project/
├── CLAUDE.md
├── PLAN_IMPLEMENTACION.md
├── README.md
├── requirements.txt
├── pytest.ini
├── .gitignore
├── main.py                       # adaptador primario de consola (demo)
├── bootstrap.py                  # composition root: arma todo por inyección
├── datos_iniciales.py            # flota y hospitales semilla
├── domain/
│   ├── value_objects.py          # Gravedad, TipoAmbulancia, Especialidad, NivelConsciencia, Ubicacion, SignosVitales
│   ├── errores.py
│   ├── eventos.py                # eventos de dominio (dataclasses inmutables)
│   ├── entidades/
│   │   ├── ambulancia.py
│   │   ├── emergencia.py
│   │   └── hospital.py
│   ├── estados/
│   │   ├── estados_ambulancia.py # State
│   │   └── estados_emergencia.py # State
│   ├── estrategias/
│   │   ├── despacho.py           # Strategy + Template Method
│   │   └── seleccion_hospital.py # Strategy + Null Object
│   ├── triaje/
│   │   └── reglas.py             # Chain of Responsibility
│   ├── politicas/
│   │   └── prioridad_cola.py
│   └── puertos/
│       └── salida.py             # repositorios, observador de eventos, reloj
├── application/
│   ├── puertos/
│   │   └── entrada.py            # casos de uso (interfaces) + comandos
│   ├── registros.py              # Registry/Factory de estrategias
│   ├── bus_eventos.py            # Observer (sujeto)
│   ├── despacho_service.py       # implementa los casos de uso de despacho
│   ├── ciclo_ambulancia_service.py
│   └── consultas_service.py
├── adapters/
│   ├── entrada/
│   │   ├── cli.py                # opcional: si main.py crece, mover aquí
│   │   └── api/
│   │       ├── app.py
│   │       ├── esquemas.py       # modelos pydantic (solo aquí)
│   │       ├── rutas_emergencias.py
│   │       ├── rutas_ambulancias.py
│   │       ├── rutas_hospitales.py
│   │       └── manejo_errores.py
│   └── salida/
│       ├── persistencia/
│       │   ├── memoria/          # un repo por agregado
│       │   └── sqlite/           # un repo por agregado + esquema.sql
│       ├── notificacion/
│       │   ├── hospital_notificador.py
│       │   └── auditoria_log.py
│       └── reloj_sistema.py
├── frontend/                     # Fase 9: cliente React (Vite), solo consume la API
│   └── src/{api,dominio,hooks,componentes}/
├── tests/
│   ├── conftest.py
│   ├── dobles.py                 # RelojFijo, ObservadorEspia
│   ├── unit/domain/...
│   ├── unit/application/...
│   ├── contrato/                 # mismos tests contra repos de memoria y SQLite
│   └── api/
└── docs/
    ├── uml.md                    # diagrama Mermaid
    ├── decisiones_arquitectura.md
    └── registro_cambios_ia.md
```

---

## Fase 0 — Preparación

1. Si `smart_dispatch_project/` no es un repositorio git, `git init` y un primer commit con el
   código actual tal cual (`fase 0: estado inicial`), para tener una línea base que mostrar en
   la defensa.
2. Crear `.gitignore` (`__pycache__/`, `*.pyc`, `.pytest_cache/`, `*.db`, `.venv/`) y borrar los
   `__pycache__` existentes del control de versiones.
3. `requirements.txt`: `fastapi`, `uvicorn[standard]`, `httpx` (TestClient), `pytest`,
   `pytest-cov`. Sin SQLAlchemy: la persistencia usa `sqlite3` de la librería estándar.
4. `pytest.ini` con `testpaths = tests` y `pythonpath = .`.
5. Crear `docs/registro_cambios_ia.md` con este encabezado y formato por entrada:

   ```markdown
   ## Fase N — <título>
   - **Prompt dado a Claude Code:** <copiar literal>
   - **Qué generó / qué decidió Claude Code:** <resumen breve y honesto, incluyendo alternativas que descartó>
   - **Archivos tocados:** ...
   - **Auditoría del equipo:** _(PENDIENTE — la escriben los estudiantes)_
   ```

   **Importante:** Claude Code nunca rellena la sección “Auditoría del equipo” ni inventa código
   “propuesto por la IA” que no existió. Esa sección es evaluada y la escriben los estudiantes.

**Criterio de cierre:** `pytest` corre (aunque haya 0 tests) y `python main.py` sigue igual.

---

## Fase 1 — Corrección base + tests (D1–D9)

### 1.1 Value objects y errores (`domain/value_objects.py`, `domain/errores.py`)

```python
class Gravedad(Enum):
    ROJO = 1        # el valor es la prioridad: menor = más urgente
    AMARILLO = 2
    VERDE = 3       # se usa en la Fase 4
    NEGRO = 4       # se usa en la Fase 4
    @property
    def prioridad(self) -> int: return self.value

class TipoAmbulancia(Enum):
    BASICA = "BASICA"
    MEDICALIZADA = "MEDICALIZADA"

@dataclass(frozen=True)
class Ubicacion:
    latitud: float
    longitud: float
    def distancia_km(self, otra: "Ubicacion") -> float: ...  # Haversine, radio 6371 km
```

`Ubicacion.__post_init__` valida rangos (lat −90..90, lon −180..180). La distancia de Haversine
es matemática pura, así que va en el dominio y no necesita puerto.

Errores: `ErrorDominio` (base), `TransicionInvalidaError`, `RecursoNoEncontradoError`,
`TriajeNoSoportadoError`, `DatosInvalidosError`.

### 1.2 Entidades

- `Ambulancia`: `id`, `tipo: TipoAmbulancia`, `ubicacion: Ubicacion` (reemplaza
  `distancia_base_km`), `estado`, `emergencia_asignada_id: str | None`.
  `esta_disponible()` delega en `self.estado.permite_asignacion()` (sin comparar strings).
- `Emergencia`: `id`, `paciente`, `ubicacion: Ubicacion`, `gravedad: Gravedad`,
  `recibida_en: datetime`, `ambulancia_id: str | None`. (El estado de la emergencia llega en la Fase 2.)
- Mover las entidades a `domain/entidades/` y los estados a `domain/estados/`. Ojo con el
  import circular actual entre `entities.py` y `states.py`: los estados reciben la ambulancia
  como parámetro, así que usen `TYPE_CHECKING` para el type hint.

### 1.3 Eventos de dominio (`domain/eventos.py`) — arregla D6

Dataclasses `frozen=True` que heredan de `EventoDominio(ocurrido_en: datetime)`:
`AmbulanciaDespachada`, `AmbulanciaLiberada`, `SinUnidadesDisponibles`. En las fases siguientes
se añaden más. Los eventos llevan datos (ids, gravedad, tipo), **no** mensajes de texto: el
texto lo arma cada adaptador.

### 1.4 Puertos de salida (`domain/puertos/salida.py`)

```python
class RepositorioAmbulanciasPort(ABC):
    def obtener(self, id: str) -> Ambulancia: ...          # lanza RecursoNoEncontradoError
    def listar(self) -> list[Ambulancia]: ...
    def listar_disponibles(self) -> list[Ambulancia]: ...
    def guardar(self, ambulancia: Ambulancia) -> None: ...

class RepositorioEmergenciasPort(ABC):
    def obtener(self, id: str) -> Emergencia: ...
    def listar(self) -> list[Emergencia]: ...
    def guardar(self, emergencia: Emergencia) -> None: ...
    def siguiente_id(self) -> str: ...                      # "EMG-0001", ...

class ObservadorEventosPort(ABC):
    def manejar(self, evento: EventoDominio) -> None: ...

class RelojPort(ABC):
    def ahora(self) -> datetime: ...
```

Renombrar `RepositorioFlotaPort` → `RepositorioAmbulanciasPort` (anotarlo en el registro).

### 1.5 Estrategias de despacho — arregla D2, D3, D4 (Strategy + Template Method)

```python
class EstrategiaDespacho(ABC):
    """Template Method: el algoritmo de selección es fijo; cada gravedad solo
    define qué tipos prefiere y si acepta otros tipos como respaldo."""
    def seleccionar_unidad(self, emergencia, disponibles) -> Ambulancia | None:
        candidatas = [a for a in disponibles if a.tipo in self.tipos_preferidos()]
        if not candidatas and self.acepta_respaldo():
            candidatas = [a for a in disponibles if a.tipo in self.tipos_respaldo()]
        return min(candidatas, key=lambda a: a.ubicacion.distancia_km(emergencia.ubicacion), default=None)

    @abstractmethod
    def tipos_preferidos(self) -> set[TipoAmbulancia]: ...
    def tipos_respaldo(self) -> set[TipoAmbulancia]: return set(TipoAmbulancia)
    def acepta_respaldo(self) -> bool: return True
```

`EstrategiaCodigoRojo` (prefiere MEDICALIZADA) y `EstrategiaCodigoAmarillo` (prefiere BASICA)
quedan de 2–3 líneas cada una.

### 1.6 Registro de estrategias (`application/registros.py`) — arregla D2 (Factory/Registry)

```python
class RegistroEstrategiasDespacho:
    def registrar(self, gravedad: Gravedad, estrategia: EstrategiaDespacho) -> None
    def obtener(self, gravedad: Gravedad) -> EstrategiaDespacho   # TriajeNoSoportadoError si no existe
```

Se llena en `bootstrap.py`. `DespachoService` lo recibe por constructor. Agregar una gravedad
nueva = una clase nueva + una línea en `bootstrap.py`, sin tocar el servicio (eso es OCP; el
composition root es el único lugar que puede conocer las clases concretas).

### 1.7 Bus de eventos (`application/bus_eventos.py`) — Observer

`BusEventos` con `suscribir(observador: ObservadorEventosPort)` y `publicar(evento)`. Un
observador que lanza una excepción no debe impedir que los demás reciban el evento: se captura,
se sigue con los demás y la excepción no se propaga al caso de uso.

### 1.8 Puertos de entrada (`application/puertos/entrada.py`) — arregla D1

```python
@dataclass(frozen=True)
class RegistrarEmergenciaComando:
    paciente: str
    latitud: float
    longitud: float
    gravedad: Gravedad                    # en la Fase 4 pasa a ser opcional (Gravedad | None)

@dataclass(frozen=True)
class ResultadoDespacho:
    emergencia_id: str
    estado: str
    ambulancia_id: str | None

class RegistrarEmergenciaUseCase(ABC):
    def ejecutar(self, comando: RegistrarEmergenciaComando) -> ResultadoDespacho: ...

class LiberarAmbulanciaUseCase(ABC):
    def ejecutar(self, ambulancia_id: str) -> None: ...
```

`DespachoService` implementa `RegistrarEmergenciaUseCase`; `CicloAmbulanciaService`, el de
liberar. `main.py` y, más adelante, la API **solo** dependen de estas interfaces.

### 1.9 Adaptadores de salida

- Separar el repositorio en memoria por agregado: `adapters/salida/persistencia/memoria/`.
  El repo en memoria guarda **copias** (`copy.deepcopy`) para comportarse igual que SQLite
  (si no, los tests pasan en memoria y fallan en SQLite).
- `HospitalNotificadorAdapter` y `AuditoriaLogAdapter` implementan `ObservadorEventosPort`.
  Para formatear cada tipo de evento usan un diccionario `{TipoEvento: formateador}`, no
  `isinstance` encadenados. Un evento sin formateador se ignora (hospital) o se registra de forma
  genérica (auditoría).
- `RelojSistemaAdapter` (`datetime.now()` vive solo aquí).

### 1.10 `bootstrap.py` y `main.py`

`bootstrap.construir_sistema(persistencia="memoria") -> Sistema`, donde `Sistema` es una
dataclass que expone los casos de uso y el bus. `main.py` reproduce la demo actual usando
`Sistema`, con coordenadas reales de Pereira (ver `datos_iniciales.py`). La prueba de “despachar
una unidad ocupada” se hace a través del caso de uso, no llamando a `unidad.despachar()` desde
`main.py`.

### 1.11 Tests (D9)

- `tests/dobles.py`: `RelojFijo`, `ObservadorEspia` (guarda los eventos recibidos).
- Dominio: `Ubicacion.distancia_km` (Pereira–Dosquebradas ≈ 4–6 km; distancia a sí misma = 0);
  cada estrategia (prefiere su tipo, usa respaldo, devuelve `None` si no hay, elige la más
  cercana); transiciones de estado válidas e inválidas.
- Aplicación: despacho exitoso publica `AmbulanciaDespachada`; gravedad no registrada lanza
  `TriajeNoSoportadoError`; liberar una ambulancia inexistente lanza `RecursoNoEncontradoError`;
  un observador que falla no rompe el despacho.

**Criterio de cierre:** D1–D9 resueltos, tests en verde, la demo imprime lo mismo que antes
(con otros textos si hace falta) y los greps de dependencias de `CLAUDE.md` vacíos.

---

## Fase 2 — Ciclo de vida completo (State)

### 2.1 Ambulancia (`domain/estados/estados_ambulancia.py`)

```
DISPONIBLE ──asignar──▶ EN_CAMINO ──llegar_a_escena──▶ EN_ESCENA ──iniciar_traslado──▶ TRASLADANDO
     ▲  │                                                   │                                │
     │  └─enviar_a_mantenimiento─▶ EN_MANTENIMIENTO         │ liberar (atendido en sitio)   llegar_a_hospital
     │                     │                                ▼                                ▼
     └──finalizar_mant.────┘◀───────────── liberar ◀──────────────────────────────────── EN_HOSPITAL
```

- La clase base `EstadoAmbulancia` implementa **todas** las transiciones lanzando
  `TransicionInvalidaError` con un mensaje claro (“No se puede iniciar traslado: AMB-02 está
  DISPONIBLE”). Cada estado concreto sobrescribe solo las transiciones válidas. Así no hay
  repetición y se cumple LSP (el contrato de la base ya dice que puede lanzar).
- `permite_asignacion()` → `True` solo en `EstadoDisponible`. Sustituye cualquier
  `nombre() == ...`.
- Propiedad `nombre` que devuelve un `Enum EstadoAmbulanciaNombre`.
- `estado_ambulancia_desde_nombre(nombre)`: diccionario `{nombre: clase}` que se usará para
  reconstruir el estado desde SQLite (Fase 6).
- Al pasar a `EN_HOSPITAL`, la ubicación de la ambulancia pasa a ser la del hospital (Fase 5;
  en esta fase dejen el hueco).

### 2.2 Emergencia (`domain/estados/estados_emergencia.py`)

```
RECIBIDA ──poner_en_espera──▶ EN_ESPERA ──asignar──▶ ASIGNADA ──marcar_atendida──▶ ATENDIDA ──cerrar──▶ CERRADA
    │                                                   ▲
    └──────────────────asignar──────────────────────────┘
RECIBIDA / EN_ESPERA ──cancelar──▶ CANCELADA
```

Mismo diseño que la ambulancia. `Emergencia` gana `estado`, `asignada_en`, `cerrada_en`.

### 2.3 Casos de uso nuevos (`CicloAmbulanciaService`)

`registrar_llegada_a_escena(id)`, `iniciar_traslado(id)`, `registrar_llegada_a_hospital(id)`,
`liberar(id)`, `enviar_a_mantenimiento(id)`, `finalizar_mantenimiento(id)`, y
`cancelar_emergencia(id)` en `DespachoService`.

Sincronización ambulancia ↔ emergencia:

| Acción sobre la ambulancia | Efecto en la emergencia asignada |
|---|---|
| `llegar_a_hospital` | `marcar_atendida` |
| `liberar` desde EN_HOSPITAL | `cerrar` |
| `liberar` desde EN_ESCENA | `marcar_atendida` + `cerrar` |

Para no meter un `if estado == ...` en el servicio, el propio estado de la ambulancia decide qué
le pasa a la emergencia: `EstadoAmbulancia.liberar(ambulancia, emergencia)` recibe la emergencia
y aplica las transiciones correspondientes. Cada transición publica `EstadoAmbulanciaCambiado` y,
según el caso, `EmergenciaCerrada`.

### 2.4 Tests

Tabla parametrizada con **todas** las combinaciones estado × transición (válidas e inválidas)
para ambulancia y para emergencia. Test del recorrido completo de punta a punta.

---

## Fase 3 — Cola de prioridad (arregla D7)

### 3.1 Política (`domain/politicas/prioridad_cola.py`)

```python
class PoliticaPrioridadCola:
    """Ordena las emergencias en espera: primero por gravedad.prioridad y,
    con igual gravedad, la que lleva más tiempo esperando."""
    def ordenar(self, pendientes: list[Emergencia]) -> list[Emergencia]: ...
```

**Decisión de diseño:** la cola **no** es una estructura en memoria aparte. Las emergencias
pendientes son simplemente las que están en estado `EN_ESPERA` en el repositorio, y la política
decide el orden. Así la cola sobrevive a reinicios cuando se use SQLite y no hay dos fuentes de
verdad. Añadir `RepositorioEmergenciasPort.listar_en_espera()`.

(Opcional, si el equipo lo quiere: envejecimiento — subir un nivel de prioridad cada N minutos
de espera — como una segunda política inyectable. No lo implementes sin confirmación.)

### 3.2 Flujo

- `registrar_emergencia`: si la estrategia devuelve `None` → `emergencia.poner_en_espera()`,
  guardar, publicar `EmergenciaEnEspera(posicion_en_cola=...)`. **Ya no se lanza excepción**;
  el resultado devuelve `estado=EN_ESPERA`.
- Después de `liberar` y de `finalizar_mantenimiento`, el servicio llama a
  `DespachoService.procesar_cola()`: recorre las pendientes en el orden de la política e intenta
  asignar cada una con su estrategia. Una emergencia que no se puede atender (por ejemplo, VERDE
  que solo acepta BASICA) no bloquea a las que vienen detrás. Publica
  `EmergenciaAsignadaDesdeCola`.
- Caso de uso de consulta `ListarPendientesUseCase` → lista ordenada con posición y minutos de
  espera (minutos calculados con `RelojPort`).

### 3.3 Tests

Orden por gravedad; desempate por antigüedad; liberar una ambulancia asigna automáticamente la
pendiente más urgente; una pendiente incompatible no bloquea la cola; con varias liberaciones se
vacía en el orden correcto.

---

## Fase 4 — Triaje automático (Chain of Responsibility) + VERDE / NEGRO

### 4.1 Signos vitales (`domain/value_objects.py`)

```python
class NivelConsciencia(Enum):   # escala AVPU
    ALERTA = "A"; VERBAL = "V"; DOLOR = "P"; NO_RESPONDE = "U"

@dataclass(frozen=True)
class SignosVitales:
    respira: bool
    frecuencia_cardiaca: int      # lpm, validar 0..300
    saturacion_o2: int            # %, validar 0..100
    nivel_consciencia: NivelConsciencia
    sangrado_activo: bool = False
    puede_caminar: bool = True
```

### 4.2 Cadena (`domain/triaje/reglas.py`)

```python
class ReglaTriaje(ABC):
    """Chain of Responsibility: cada regla decide si puede clasificar al paciente;
    si no, delega a la siguiente. Agregar una regla clínica no modifica las demás."""
    def __init__(self, siguiente: "ReglaTriaje | None" = None): ...
    def evaluar(self, signos) -> ResultadoTriaje:
        resultado = self._evaluar(signos)
        return resultado if resultado is not None else self._siguiente.evaluar(signos)
    @abstractmethod
    def _evaluar(self, signos) -> ResultadoTriaje | None: ...
```

`ResultadoTriaje(gravedad, regla_aplicada: str, motivo: str)` para que el resultado se pueda
explicar (sirve en la API y en la defensa).

Reglas, en este orden (los umbrales son **ilustrativos** y académicos, inspirados en START; el
README debe aclararlo):

1. `ReglaSinSignosVitales` — no respira y FC = 0 → NEGRO
2. `ReglaInconsciencia` — AVPU = P o U → ROJO
3. `ReglaSaturacionCritica` — SpO₂ < 90 → ROJO
4. `ReglaFrecuenciaCardiacaCritica` — FC < 40 o > 140 → ROJO
5. `ReglaSangradoActivo` — sangrado activo → AMARILLO
6. `ReglaFrecuenciaCardiacaAlterada` — FC 40–50 o 120–140 → AMARILLO
7. `ReglaNoDeambula` — no puede caminar → AMARILLO
8. `ReglaPorDefecto` — → VERDE (siempre responde; es el final de la cadena)

La cadena se arma en `bootstrap.py` (función `construir_cadena_triaje()`), no dentro del dominio.

### 4.3 Integración

- `RegistrarEmergenciaComando` acepta `gravedad` **o** `signos_vitales` (al menos uno;
  `DatosInvalidosError` si faltan los dos). Si viene `gravedad`, se respeta (decisión manual del
  operador) y se registra `origen_triaje = MANUAL`; si no, se evalúa la cadena y
  `origen_triaje = AUTOMATICO`. La emergencia guarda `signos_vitales` y `motivo_triaje`.
- Caso de uso `EvaluarTriajeUseCase` para previsualizar sin registrar.
- Evento `TriajeRealizado`.

### 4.4 VERDE y NEGRO (demostración de OCP)

- `EstrategiaCodigoVerde`: solo BASICA, `acepta_respaldo() = False` (no consume medicalizadas).
- `EstrategiaCodigoNegro`: solo BASICA, sin respaldo; por `Gravedad.prioridad` queda al final
  de la cola.
- Registrarlas en `bootstrap.py`. **Comprobación para la defensa:** el diff de esta subfase no
  debe tocar `despacho_service.py` ni las otras estrategias. Si hace falta tocarlos, detente y
  avisa: es señal de que la Fase 1 quedó mal.

### 4.5 Tests

Un caso por regla, casos frontera (SpO₂ 89 vs 90, FC 140 vs 141), que el orden de la cadena
importe (inconsciente + sangrado → ROJO), que el triaje manual tenga prioridad, y que VERDE
nunca tome una medicalizada aunque sea la única disponible (queda EN_ESPERA).

---

## Fase 5 — Hospitales y selección de destino

### 5.1 Entidad `Hospital` (`domain/entidades/hospital.py`)

`id`, `nombre`, `ubicacion`, `especialidades: frozenset[Especialidad]`, `camas_disponibles`,
`camas_uci_disponibles`. Métodos `reservar_cama(requiere_uci: bool)` y
`liberar_cama(requiere_uci: bool)` que validan la capacidad (`TransicionInvalidaError` si no
hay cama). `Especialidad` es un Enum: `GENERAL, TRAUMA, CARDIOLOGIA, PEDIATRIA, NEUROLOGIA,
QUEMADOS`.

`Emergencia` gana `especialidad_requerida: Especialidad = GENERAL`, `hospital_destino_id` y
`requiere_uci` (True para ROJO).

### 5.2 Estrategias (`domain/estrategias/seleccion_hospital.py`)

```python
class EstrategiaSeleccionHospital(ABC):
    def seleccionar(self, emergencia, hospitales) -> Hospital | None
```

Función auxiliar compartida `filtrar_por_especialidad(...)`: si la emergencia pide una
especialidad, primero se buscan hospitales que la tengan; si ninguno tiene cama, se usa
cualquiera con cama. Concretas:

- `HospitalMasCercanoConUCI` (ROJO): con UCI libre, el más cercano.
- `HospitalMasCercanoConCama` (AMARILLO, VERDE).
- `SinHospitalDestino` (NEGRO): **Null Object**, devuelve `None` y el flujo continúa sin
  traslado. Explicar en el docstring por qué es mejor que un `if gravedad == NEGRO`.

Registro `RegistroEstrategiasHospital` (igual que el de despacho), indexado por `Gravedad`.

### 5.3 Flujo

- Al despachar: se elige la ambulancia, luego el hospital, se reserva la cama, se guardan los
  tres agregados y se publica `HospitalAsignado`.
- Si hay ambulancia pero ningún hospital tiene cama (y la estrategia no es Null Object): la
  emergencia se despacha igual (la atención prehospitalaria no espera), se publica
  `SinCapacidadHospitalaria` y el destino queda por definir. Añadir el caso de uso
  `ReasignarHospitalUseCase` para resolverlo después.
- `liberar` desde EN_ESCENA (atendido en sitio) → `liberar_cama` en el hospital reservado.
- `llegar_a_hospital` → la ubicación de la ambulancia pasa a ser la del hospital (así la
  siguiente asignación por distancia es realista).
- `HospitalNotificadorAdapter` ahora notifica al hospital concreto: “🏥 [Clínica del Norte]
  Recibirá a Carlos Pérez (ROJO, UCI) en AMB-03”.
- `RepositorioHospitalesPort` (obtener, listar, guardar) + adaptador en memoria.
- `ListarHospitalesUseCase` y `LiberarCamaUseCase` (alta de un paciente; necesario para que la
  demo no se quede sin camas).

### 5.4 Datos iniciales (`datos_iniciales.py`)

4–5 hospitales **ficticios** (no usar nombres de instituciones reales) y 6–8 ambulancias
repartidas por Pereira y Dosquebradas, con coordenadas plausibles del área metropolitana
(≈ 4.81 N, −75.69 W). Mezclar especialidades y capacidades para que la demo muestre: un ROJO que
va al hospital con UCI aunque no sea el más cercano, un hospital lleno y una especialidad.

### 5.5 Tests

Cada estrategia de hospital; reserva y liberación de camas; ROJO prefiere UCI; respaldo cuando
la especialidad no tiene cama; NEGRO sin hospital; flujo `SinCapacidadHospitalaria`.

---

## Fase 6 — Persistencia SQLite (demostración de DIP / LSP)

1. `adapters/salida/persistencia/sqlite/`:
   - `esquema.sql` con las tablas `ambulancias`, `emergencias` y `hospitales`. Estados y enums se
     guardan como TEXT; ubicación como dos REAL; signos vitales como JSON (TEXT); especialidades
     como JSON.
   - `conexion.py`: crea la conexión, aplica el esquema si no existe, `row_factory`.
   - Un repositorio por agregado que implementa el puerto correspondiente. Toda la conversión
     fila ↔ entidad vive en mapeadores dentro del adaptador. El estado se reconstruye con
     `estado_*_desde_nombre` (Fase 2), sin `if`.
   - `siguiente_id()` basado en la base de datos, no en un contador en memoria.
2. `bootstrap.py`: elige la persistencia con un diccionario
   `{"memoria": construir_repos_memoria, "sqlite": construir_repos_sqlite}` y la variable de
   entorno `SMART_DISPATCH_PERSISTENCIA` (por defecto `memoria`), más `SMART_DISPATCH_DB`
   (por defecto `smart_dispatch.db`). Si la base está vacía, se siembra con `datos_iniciales.py`.
3. **Unidad de trabajo:** el despacho guarda tres agregados. Para no dejar datos a medias, añadan
   un puerto mínimo `UnidadDeTrabajoPort` (context manager con commit/rollback). En memoria es un
   no-op; en SQLite es una transacción. Mantenerlo simple; si el equipo lo considera excesivo,
   documentar la limitación en `decisiones_arquitectura.md` en lugar de implementarlo.
4. **Tests de contrato (`tests/contrato/`)**: una sola batería de tests parametrizada con una
   fixture que entrega los repos de memoria **y** los de SQLite (`tmp_path`). Ambos deben pasar
   exactamente los mismos tests. Este es el argumento de LSP para la defensa: cualquier
   implementación del puerto es intercambiable.
5. Test de integración: registrar emergencias con SQLite, crear un sistema nuevo sobre el mismo
   archivo y comprobar que la cola de pendientes se conserva.

**Criterio de cierre:** `SMART_DISPATCH_PERSISTENCIA=sqlite python main.py` funciona y
`application/` y `domain/` no cambiaron (salvo el puerto de unidad de trabajo, si se añadió).

---

## Fase 7 — API REST (FastAPI) como adaptador primario

1. `adapters/entrada/api/app.py`: `crear_app(sistema: Sistema | None = None) -> FastAPI`. Si no
   recibe `sistema`, usa `bootstrap.construir_sistema()` con la configuración del entorno. El
   sistema se guarda en `app.state` y las rutas lo obtienen con `Depends`. Exportar
   `app = crear_app()` para uvicorn.
2. `esquemas.py`: modelos pydantic de request/response. **Pydantic solo existe en este paquete**;
   las rutas convierten esquema → comando de aplicación → esquema de respuesta.
3. Endpoints:

   | Método | Ruta | Caso de uso | Respuesta |
   |---|---|---|---|
   | POST | `/emergencias` | RegistrarEmergencia | 201 (asignada) o 202 (en espera) |
   | GET | `/emergencias` (`?estado=`) | Consultas | 200 |
   | GET | `/emergencias/pendientes` | ListarPendientes | 200, ordenadas con posición |
   | GET | `/emergencias/{id}` | Consultas | 200 / 404 |
   | POST | `/emergencias/{id}/cancelar` | CancelarEmergencia | 200 / 409 |
   | POST | `/emergencias/{id}/reasignar-hospital` | ReasignarHospital | 200 / 409 |
   | POST | `/triaje/evaluar` | EvaluarTriaje | 200 (sin registrar nada) |
   | GET | `/ambulancias` (`?estado=`) | Consultas | 200 |
   | GET | `/ambulancias/{id}` | Consultas | 200 / 404 |
   | POST | `/ambulancias/{id}/llegada-escena` | Ciclo | 200 / 409 |
   | POST | `/ambulancias/{id}/traslado` | Ciclo | 200 / 409 |
   | POST | `/ambulancias/{id}/llegada-hospital` | Ciclo | 200 / 409 |
   | POST | `/ambulancias/{id}/liberar` | Ciclo | 200 / 409 |
   | POST | `/ambulancias/{id}/mantenimiento` | Ciclo | 200 / 409 |
   | POST | `/ambulancias/{id}/fin-mantenimiento` | Ciclo | 200 / 409 |
   | GET | `/hospitales` | ListarHospitales | 200 |
   | POST | `/hospitales/{id}/alta-paciente` | LiberarCama | 200 / 409 |
   | GET | `/salud` | — | 200 |

4. `manejo_errores.py`: un diccionario `{TipoError: código HTTP}`
   (`RecursoNoEncontradoError → 404`, `TransicionInvalidaError → 409`,
   `DatosInvalidosError / TriajeNoSoportadoError → 422`) registrado con un solo
   `exception_handler(ErrorDominio)`. Cuerpo de error uniforme: `{"error": tipo, "detalle": msg}`.
5. Los observadores de consola siguen funcionando con la API (se ven en la terminal de uvicorn).
6. Swagger (`/docs`) con descripciones y ejemplos en los esquemas: es lo que se va a mostrar en
   la defensa.
7. Tests (`tests/api/`) con `TestClient` sobre `crear_app(sistema_de_prueba)`: flujo completo
   (crear → llegada a escena → traslado → llegada a hospital → liberar → la pendiente se asigna
   sola), y los códigos 404, 409 y 422.
8. **Prueba de la hexagonal:** `main.py` (consola) y la API usan el mismo `bootstrap` y los
   mismos casos de uso; `domain/` y `application/` no se tocan en esta fase. Verificarlo con
   `git diff --stat` contra el commit de la Fase 6 y anotarlo en el registro.

---

## Fase 8 — Documentación, UML y limpieza

1. `docs/uml.md`: diagrama de clases en **Mermaid** que refleje el código **real** final, dividido
   en vistas para que sea legible:
   - Vista general hexagonal (paquetes y dirección de dependencias).
   - Dominio: entidades, value objects, State (ambulancia y emergencia), estrategias, cadena de
     triaje.
   - Aplicación: casos de uso, servicios, registros, bus.
   - Adaptadores: API, repos de memoria y SQLite, notificadores.
   - Diagrama de estados (`stateDiagram-v2`) de la ambulancia y de la emergencia.
   - Diagrama de secuencia de `POST /emergencias` de punta a punta.
   Usar el estereotipo `<<interface>>` en los puertos y anotar cada patrón con una nota.
2. `docs/decisiones_arquitectura.md`: una sección corta por decisión (contexto → decisión →
   alternativa descartada → consecuencia): hexagonal, registro de estrategias en el composition
   root, cola como estado en el repositorio, Null Object para NEGRO, eventos tipados frente a
   strings, sqlite3 frente a SQLAlchemy, unidad de trabajo.
3. Tabla “Patrón → problema que resuelve → archivo” en el README (Strategy, Template Method,
   State, Observer, Chain of Responsibility, Factory/Registry, Null Object).
4. README actualizado: instalación, cómo correr la consola, la API y los tests, cómo cambiar la
   persistencia, ejemplos de `curl` y la nota de que los umbrales de triaje son ilustrativos.
5. Revisión final: `pytest --cov=domain --cov=application` (meta ≥ 85 % en esas dos capas),
   greps de dependencias, buscar `if .* == "` y `elif` en domain/application y justificar o
   eliminar los que queden, y que no queden `print` fuera de los adaptadores.
6. **No** generar la sección “Auditoría del equipo” del registro ni modificar `Bitacora IA.pdf`.
   Dejar al final de `docs/registro_cambios_ia.md` una lista de los puntos donde el equipo
   corrigió o rechazó propuestas de Claude Code durante el desarrollo, si los hubo, para que lo
   pasen a la bitácora oficial.

---

## Fase 9 — Frontend web (React + JavaScript)

Objetivo: una interfaz visual e interactiva que sea **otro cliente** del servidor. Solo habla
HTTP/JSON con la API de la Fase 7; `domain/` y `application/` **no se tocan**. Es la prueba
más visible del modelo cliente-servidor: consola, Swagger y navegador usan el mismo núcleo.

### 9.1 Stack
- **Vite + React 18 + JavaScript** (sin TypeScript), en `frontend/` en la raíz del repo, con su
  propio `package.json`.
- **react-leaflet + Leaflet** con mapa de OpenStreetMap centrado en Pereira
  (4.8133, -75.6961, el mismo `CENTRO` de `tests/dobles.py`).
- Sin librería de estado global ni de componentes: `useState`/`useReducer` y CSS propio.
- Tests con **Vitest + React Testing Library** (`fetch` mockeado).

### 9.2 Cambio mínimo en el backend (solo el adaptador de la API)
1. `adapters/entrada/api/app.py`: añadir `CORSMiddleware` en `crear_app`, con los orígenes
   leídos de la variable `SMART_DISPATCH_CORS` (separados por coma; por defecto
   `http://localhost:5173`, el puerto de Vite).
2. Test `tests/api/test_api_cors.py`: el preflight `OPTIONS` desde el origen permitido devuelve
   `access-control-allow-origin`; desde un origen no permitido, no.
3. Nada en `domain/`, `application/` ni `bootstrap.py`. Verificarlo con `git diff --stat`
   contra el commit de la Fase 8 y anotarlo en el registro.

### 9.3 Estructura del frontend
```
frontend/
├── package.json, vite.config.js, index.html
└── src/
    ├── main.jsx, App.jsx
    ├── api/
    │   ├── cliente.js            # ÚNICO lugar con fetch y la URL base (VITE_API_URL)
    │   └── emergencias.js, ambulancias.js, hospitales.js, triaje.js
    ├── dominio/
    │   ├── constantes.js         # Gravedad, EstadoAmbulancia, EstadoEmergencia... (Object.freeze)
    │   └── presentacion.js       # diccionarios {gravedad: color}, {estado: icono}, {estado: acciones}
    ├── hooks/
    │   └── usePolling.js         # refresco cada 3 s y refresco inmediato tras cada acción
    └── componentes/
        ├── Mapa.jsx, FormularioEmergencia.jsx, ColaPendientes.jsx
        ├── PanelAmbulancias.jsx, PanelHospitales.jsx, DetalleEmergencia.jsx
        └── AvisoError.jsx
```

Las reglas de CLAUDE.md se trasladan al frontend:
- **Nada de `if/else` ni `switch` por tipo** (regla 2): colores, íconos y acciones disponibles
  salen de los diccionarios de `dominio/presentacion.js`.
- **Sin strings mágicos** (regla 3): los componentes usan `dominio/constantes.js`, con los mismos
  nombres que expone la API. Gravedad: `ROJO`, `AMARILLO`, `VERDE`, `NEGRO`. Ambulancia
  (`domain/estados/estados_ambulancia.py`): `DISPONIBLE`, `EN_CAMINO`, `EN_ESCENA`,
  `TRASLADANDO`, `EN_HOSPITAL`, `EN_MANTENIMIENTO`. Emergencia
  (`domain/estados/estados_emergencia.py`): `RECIBIDA`, `EN_ESPERA`, `ASIGNADA`, `ATENDIDA`,
  `CERRADA`, `CANCELADA`.
- **El servidor es la autoridad.** El diccionario `{estado: acciones}` solo decide qué botones se
  muestran. Si la API responde 404/409/422, se muestra el `detalle` del cuerpo
  `{"error", "detalle"}` en `AvisoError`. Ninguna regla de negocio (triaje, prioridad de la cola,
  selección de hospital) se reimplementa en JavaScript.
- Archivos de ~200 líneas como máximo.

### 9.4 Pantallas (todas usan endpoints que ya existen)

| Vista | Qué hace | Endpoints |
|---|---|---|
| Mapa en vivo | Marcadores de ambulancias (por estado), emergencias (color por gravedad) y hospitales. Un clic en el mapa rellena la latitud y longitud del formulario | `GET /ambulancias`, `GET /emergencias`, `GET /hospitales` |
| Registrar emergencia | Modo manual (gravedad) o modo signos vitales. "Evaluar" muestra la gravedad y la regla sin registrar nada. Al enviar indica si quedó asignada (201) o en espera (202) | `POST /triaje/evaluar`, `POST /emergencias` |
| Cola de pendientes | Lista ordenada con posición y minutos de espera | `GET /emergencias/pendientes` |
| Ambulancias | Botones de transición según el estado: llegada a escena → traslado → llegada a hospital → liberar; mantenimiento y fin de mantenimiento | `POST /ambulancias/{id}/...` |
| Detalle de emergencia | Datos, triaje y destino; cancelar y reasignar hospital | `GET /emergencias/{id}`, `POST /emergencias/{id}/cancelar`, `POST /emergencias/{id}/reasignar-hospital` |
| Hospitales | Camas y camas UCI disponibles; dar de alta (con o sin UCI) | `GET /hospitales`, `POST /hospitales/{id}/alta-paciente` |

Demo para la defensa: registrar 7 emergencias (se ocupa toda la flota), la 8.ª queda en la cola;
liberar una ambulancia desde la interfaz y ver cómo la pendiente se asigna sola en el mapa.

### 9.5 Tests
1. Vitest:
   - `api/cliente.js`: convierte una respuesta de error en `{error, detalle}`.
   - `dominio/presentacion.js`: cada valor de `constantes.js` tiene color, ícono o acciones.
   - `FormularioEmergencia`: envía el cuerpo correcto en modo manual y en modo signos vitales.
   - `PanelAmbulancias`: muestra el `detalle` cuando la API responde 409.
2. Test de arquitectura del frontend (Vitest leyendo los archivos): `fetch(` solo aparece en
   `src/api/`.
3. `pytest -q` sigue en verde, con el test de CORS incluido.

### 9.6 Documentación y cierre
1. README: sección "Frontend" (levantar la API con uvicorn, luego
   `cd frontend && npm install && npm run dev`; variables `SMART_DISPATCH_CORS` y `VITE_API_URL`).
2. `docs/uml.md`: añadir el frontend como cliente externo en la vista hexagonal.
3. `docs/decisiones_arquitectura.md`: decisión "frontend como cliente separado + CORS + polling".
   Alternativas descartadas: servir HTML desde FastAPI, Streamlit y WebSocket. WebSocket queda
   como mejora futura, conectado al bus de eventos como un observador más.
4. `.gitignore`: `frontend/node_modules/` y `frontend/dist/`.
5. Entrada en `docs/registro_cambios_ia.md` y commit
   `fase 9: frontend React (mapa, despacho, cola y hospitales)`.

**Criterio de cierre:** `pytest -q` y `npm test` en verde; `python main.py` sigue funcionando;
greps de dependencias vacíos; `git diff --stat` contra la Fase 8 sin cambios en `domain/` ni
`application/`; la demo de 9.4 funciona de punta a punta en el navegador con la API corriendo.

---

## Checklist rápida para la defensa (relación con la rúbrica)

- **Criterio 1 (estilo):** greps de dependencias limpios; la consola y la API comparten el
  núcleo; SQLite se cambia por variable de entorno sin tocar el núcleo.
- **Criterio 2 (SOLID):** VERDE/NEGRO sin tocar el servicio (OCP); tests de contrato memoria =
  SQLite (LSP); puertos inyectados (DIP); servicios separados por caso de uso (SRP/ISP).
- **Criterio 3 (patrones):** cada patrón con su docstring de “qué problema resuelve” y su fila en
  la tabla del README.
- **Criterio 5 (UML):** `docs/uml.md` generado al final a partir del código real.
- **Cliente-servidor (Fase 9):** el frontend React es un cliente separado que solo usa la API;
  consola, Swagger y navegador comparten el mismo núcleo sin cambios en `domain/` ni
  `application/`.
