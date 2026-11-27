# Diagramas UML — Smart Dispatch

Diagramas en **Mermaid**, generados a partir del código real al cierre de la Fase 8
(se visualizan en GitHub, en VS Code con la extensión *Markdown Preview Mermaid Support* o en
<https://mermaid.live>). Cada vista cubre una capa; los patrones se señalan con notas.

Contenido:

1. [Vista general hexagonal](#1-vista-general-hexagonal)
2. [Dominio](#2-dominio) — 2a entidades y value objects · 2b State · 2c estrategias y triaje
3. [Aplicación](#3-aplicación)
4. [Adaptadores](#4-adaptadores)
5. [Diagramas de estados](#5-diagramas-de-estados)
6. [Secuencia de `POST /emergencias`](#6-secuencia-de-post-emergencias)

---

## 1. Vista general hexagonal

La dependencia siempre apunta hacia adentro: `adapters → application → domain`. Los adaptadores
secundarios implementan puertos que **define el dominio** (por eso la flecha de `implementa`
sale del adaptador). `bootstrap.py` es el único lugar que conoce todas las clases concretas.
El frontend React (Fase 9) queda **fuera** del hexágono: es un cliente externo que solo conoce
la API HTTP, igual que Swagger o `curl`.

```mermaid
flowchart TB
    WEB["frontend/ React (Fase 9)<br/>cliente en el navegador"]

    subgraph PRIM["Adaptadores primarios (adapters/entrada)"]
        CLI["main.py<br/>consola"]
        API["api/ FastAPI<br/>rutas, esquemas, errores"]
    end

    subgraph APP["application/"]
        PE["puertos/entrada.py<br/>casos de uso (interfaces) y comandos"]
        SRV["Servicios<br/>DespachoService, CicloAmbulanciaService,<br/>HospitalService, ConsultasService,<br/>TriajeService, AsignadorHospital"]
        REG["registros.py, bus_eventos.py"]
    end

    subgraph DOM["domain/ (Python puro)"]
        NUC["entidades, value objects,<br/>estados, estrategias,<br/>triaje, politicas, eventos"]
        PS["puertos/salida.py<br/>repositorios, observador,<br/>reloj, unidad de trabajo"]
    end

    subgraph SEC["Adaptadores secundarios (adapters/salida)"]
        MEM["persistencia/memoria"]
        SQL["persistencia/sqlite"]
        NOT["notificacion<br/>hospital y auditoria"]
        CLK["reloj_sistema"]
    end

    BOOT["bootstrap.py + fabricas_persistencia.py<br/>composition root"]

    WEB -->|HTTP/JSON + CORS| API
    CLI -->|usa| PE
    API -->|usa| PE
    SRV -.->|implementa| PE
    SRV -->|usa| NUC
    SRV -->|usa| PS
    REG --> NUC
    MEM -.->|implementa| PS
    SQL -.->|implementa| PS
    NOT -.->|implementa| PS
    CLK -.->|implementa| PS
    BOOT ==>|construye e inyecta| SRV
    BOOT ==>|elige| SEC
    BOOT ==>|entrega el Sistema| PRIM
```

---

## 2. Dominio

### 2a. Entidades y value objects

```mermaid
classDiagram
    class Ambulancia {
        +str id
        +TipoAmbulancia tipo
        +Ubicacion ubicacion
        +EstadoAmbulancia estado
        +str emergencia_asignada_id
        +esta_disponible() bool
        +despachar(emergencia_id)
        +llegar_a_escena()
        +iniciar_traslado()
        +llegar_a_hospital(emergencia, hospital)
        +liberar(emergencia, ahora)
        +enviar_a_mantenimiento()
        +finalizar_mantenimiento()
    }
    class Emergencia {
        +str id
        +str paciente
        +Ubicacion ubicacion
        +Gravedad gravedad
        +EstadoEmergencia estado
        +datetime recibida_en
        +str ambulancia_id
        +str hospital_destino_id
        +Especialidad especialidad_requerida
        +bool requiere_uci
        +SignosVitales signos_vitales
        +str motivo_triaje
        +OrigenTriaje origen_triaje
        +poner_en_espera()
        +asignar(ambulancia_id, ahora)
        +asignar_hospital(hospital_id)
        +marcar_atendida()
        +cerrar(ahora)
        +cancelar()
    }
    class Hospital {
        +str id
        +str nombre
        +Ubicacion ubicacion
        +frozenset especialidades
        +int camas_disponibles
        +int camas_uci_disponibles
        +int capacidad_camas
        +int capacidad_uci
        +tiene_cama(requiere_uci) bool
        +reservar_cama(requiere_uci)
        +liberar_cama(requiere_uci)
    }
    class Ubicacion {
        <<value object>>
        +float latitud
        +float longitud
        +distancia_km(otra) float
    }
    class SignosVitales {
        <<value object>>
        +bool respira
        +int frecuencia_cardiaca
        +int saturacion_o2
        +NivelConsciencia nivel_consciencia
        +bool sangrado_activo
        +bool puede_caminar
    }
    class Gravedad {
        <<enumeration>>
        ROJO
        AMARILLO
        VERDE
        NEGRO
        +prioridad int
        +requiere_uci bool
    }
    class TipoAmbulancia {
        <<enumeration>>
        BASICA
        MEDICALIZADA
    }
    class Especialidad {
        <<enumeration>>
        GENERAL
        TRAUMA
        CARDIOLOGIA
        PEDIATRIA
        NEUROLOGIA
        QUEMADOS
    }
    class NivelConsciencia {
        <<enumeration>>
        ALERTA
        VERBAL
        DOLOR
        NO_RESPONDE
    }
    class OrigenTriaje {
        <<enumeration>>
        MANUAL
        AUTOMATICO
    }
    class ErrorDominio {
        <<exception>>
    }
    ErrorDominio <|-- TransicionInvalidaError
    ErrorDominio <|-- RecursoNoEncontradoError
    ErrorDominio <|-- TriajeNoSoportadoError
    ErrorDominio <|-- DatosInvalidosError

    Ambulancia --> Ubicacion
    Ambulancia --> TipoAmbulancia
    Emergencia --> Ubicacion
    Emergencia --> Gravedad
    Emergencia --> Especialidad
    Emergencia --> OrigenTriaje
    Emergencia --> SignosVitales
    Hospital --> Ubicacion
    Hospital --> Especialidad
    SignosVitales --> NivelConsciencia
```

### 2b. State (ambulancia y emergencia)

```mermaid
classDiagram
    class EstadoAmbulancia {
        <<abstract>>
        +nombre EstadoAmbulanciaNombre
        +permite_asignacion() bool
        +libera_cama_reservada() bool
        +asignar(ambulancia)
        +llegar_a_escena(ambulancia)
        +iniciar_traslado(ambulancia)
        +llegar_a_hospital(ambulancia, emergencia, hospital)
        +liberar(ambulancia, emergencia, ahora)
        +enviar_a_mantenimiento(ambulancia)
        +finalizar_mantenimiento(ambulancia)
    }
    EstadoAmbulancia <|-- EstadoDisponible
    EstadoAmbulancia <|-- EstadoEnCamino
    EstadoAmbulancia <|-- EstadoEnEscena
    EstadoAmbulancia <|-- EstadoTrasladando
    EstadoAmbulancia <|-- EstadoEnHospital
    EstadoAmbulancia <|-- EstadoEnMantenimiento
    Ambulancia o-- EstadoAmbulancia : estado actual

    class EstadoEmergencia {
        <<abstract>>
        +nombre EstadoEmergenciaNombre
        +permite_asignar_hospital() bool
        +poner_en_espera(emergencia)
        +asignar(emergencia)
        +marcar_atendida(emergencia)
        +cerrar(emergencia)
        +cancelar(emergencia)
    }
    EstadoEmergencia <|-- EstadoRecibida
    EstadoEmergencia <|-- EstadoEnEspera
    EstadoEmergencia <|-- EstadoAsignada
    EstadoEmergencia <|-- EstadoAtendida
    EstadoEmergencia <|-- EstadoCerrada
    EstadoEmergencia <|-- EstadoCancelada
    Emergencia o-- EstadoEmergencia : estado actual

    note for EstadoAmbulancia "PATRON State. La base rechaza TODAS las transiciones con TransicionInvalidaError y cada estado concreto sobrescribe solo las validas (LSP). Resuelve: evitar if estado == ... repartidos por los servicios."
    note for EstadoEmergencia "PATRON State. Mismo diseno. Resuelve: impedir cerrar lo que nunca se atendio o cancelar lo ya asignado."
```

### 2c. Estrategias, política de cola y cadena de triaje

```mermaid
classDiagram
    class EstrategiaDespacho {
        <<abstract>>
        +seleccionar_unidad(emergencia, disponibles) Ambulancia
        +tipos_preferidos()* set
        +tipos_respaldo() set
        +acepta_respaldo() bool
    }
    EstrategiaDespacho <|-- EstrategiaCodigoRojo
    EstrategiaDespacho <|-- EstrategiaCodigoAmarillo
    EstrategiaDespacho <|-- EstrategiaCodigoVerde
    EstrategiaDespacho <|-- EstrategiaCodigoNegro
    note for EstrategiaDespacho "PATRON Strategy + Template Method. El algoritmo (filtrar por tipo, respaldo, mas cercana) es fijo, cada gravedad solo declara tipos preferidos y si acepta respaldo. VERDE y NEGRO se agregaron sin tocar nada existente (OCP)."

    class EstrategiaSeleccionHospital {
        <<abstract>>
        +seleccionar(emergencia, hospitales) Hospital
        +requiere_destino() bool
    }
    EstrategiaSeleccionHospital <|-- HospitalMasCercanoConUCI
    EstrategiaSeleccionHospital <|-- HospitalMasCercanoConCama
    EstrategiaSeleccionHospital <|-- SinHospitalDestino
    note for SinHospitalDestino "PATRON Null Object. Para NEGRO devuelve None y el flujo continua sin traslado, evita un if gravedad == NEGRO en el servicio."

    class PoliticaPrioridadCola {
        +ordenar(pendientes) list
    }

    class ReglaTriaje {
        <<abstract>>
        -ReglaTriaje siguiente
        +evaluar(signos) ResultadoTriaje
        #_evaluar(signos)* ResultadoTriaje
    }
    ReglaTriaje <|-- ReglaSinSignosVitales
    ReglaTriaje <|-- ReglaInconsciencia
    ReglaTriaje <|-- ReglaSaturacionCritica
    ReglaTriaje <|-- ReglaFrecuenciaCardiacaCritica
    ReglaTriaje <|-- ReglaSangradoActivo
    ReglaTriaje <|-- ReglaFrecuenciaCardiacaAlterada
    ReglaTriaje <|-- ReglaNoDeambula
    ReglaTriaje <|-- ReglaPorDefecto
    ReglaTriaje o-- ReglaTriaje : siguiente
    note for ReglaTriaje "PATRON Chain of Responsibility. Cada regla clasifica o delega a la siguiente, el orden se define al armar la cadena en bootstrap.py. Agregar una regla clinica no modifica las demas. Umbrales ILUSTRATIVOS."

    class ResultadoTriaje {
        <<value object>>
        +Gravedad gravedad
        +str regla_aplicada
        +str motivo
    }
    ReglaTriaje ..> ResultadoTriaje : produce
```

### Eventos de dominio (dataclasses inmutables)

```mermaid
classDiagram
    class EventoDominio {
        <<abstract>>
        +datetime ocurrido_en
    }
    EventoDominio <|-- TriajeRealizado
    EventoDominio <|-- AmbulanciaDespachada
    EventoDominio <|-- EmergenciaEnEspera
    EventoDominio <|-- EmergenciaAsignadaDesdeCola
    EventoDominio <|-- HospitalAsignado
    EventoDominio <|-- SinCapacidadHospitalaria
    EventoDominio <|-- EstadoAmbulanciaCambiado
    EventoDominio <|-- AmbulanciaLiberada
    EventoDominio <|-- EmergenciaCerrada
    EventoDominio <|-- EmergenciaCancelada
```

---

## 3. Aplicación

```mermaid
classDiagram
    class RegistrarEmergenciaUseCase {
        <<interface>>
        +ejecutar(comando) ResultadoDespacho
    }
    class CancelarEmergenciaUseCase {
        <<interface>>
        +cancelar_emergencia(id)
    }
    class ProcesarColaUseCase {
        <<interface>>
        +procesar_cola() list
    }
    class CicloAmbulanciaUseCase {
        <<interface>>
        +registrar_llegada_a_escena(id)
        +iniciar_traslado(id)
        +registrar_llegada_a_hospital(id)
        +liberar(id)
        +enviar_a_mantenimiento(id)
        +finalizar_mantenimiento(id)
    }
    class EvaluarTriajeUseCase {
        <<interface>>
        +ejecutar(signos) ResultadoTriaje
    }
    class ReasignarHospitalUseCase {
        <<interface>>
        +reasignar_hospital(emergencia_id)
    }
    class LiberarCamaUseCase {
        <<interface>>
        +liberar_cama(hospital_id, requiere_uci)
    }
    class ConsultasUseCases {
        <<interface>>
        +listar_pendientes()
        +listar_hospitales()
        +obtener_hospital(id)
        +listar_emergencias(estado)
        +obtener_emergencia(id)
        +listar_ambulancias(estado)
        +obtener_ambulancia(id)
    }

    class DespachoService
    class CicloAmbulanciaService
    class HospitalService
    class ConsultasService
    class TriajeService {
        +ejecutar(signos) ResultadoTriaje
        +clasificar(gravedad, signos) ClasificacionTriaje
    }
    class AsignadorHospital {
        +reservar(emergencia) DestinoHospital
        +anunciar(emergencia, destino)
    }
    class RegistroEstrategiasDespacho {
        +registrar(gravedad, estrategia)
        +obtener(gravedad) EstrategiaDespacho
    }
    class RegistroEstrategiasHospital {
        +registrar(gravedad, estrategia)
        +obtener(gravedad) EstrategiaSeleccionHospital
    }
    class BusEventos {
        +suscribir(observador)
        +publicar(evento)
    }

    RegistrarEmergenciaUseCase <|.. DespachoService
    CancelarEmergenciaUseCase <|.. DespachoService
    ProcesarColaUseCase <|.. DespachoService
    CicloAmbulanciaUseCase <|.. CicloAmbulanciaService
    EvaluarTriajeUseCase <|.. TriajeService
    ReasignarHospitalUseCase <|.. HospitalService
    LiberarCamaUseCase <|.. HospitalService
    ConsultasUseCases <|.. ConsultasService

    DespachoService --> TriajeService
    DespachoService --> AsignadorHospital
    DespachoService --> RegistroEstrategiasDespacho
    DespachoService --> PoliticaPrioridadCola
    DespachoService --> BusEventos
    CicloAmbulanciaService --> ProcesarColaUseCase : libera una unidad y atiende la cola
    CicloAmbulanciaService --> BusEventos
    HospitalService --> AsignadorHospital
    AsignadorHospital --> RegistroEstrategiasHospital
    AsignadorHospital --> BusEventos

    note for RegistroEstrategiasDespacho "PATRON Factory / Registry. El servicio no conoce clases concretas ni usa if/elif: agregar una gravedad es una clase mas y una linea en bootstrap.py (OCP)."
    note for BusEventos "PATRON Observer (sujeto). Los casos de uso publican hechos tipados, un observador que falla no impide que los demas reciban el evento ni rompe el caso de uso."
```

Todos los servicios reciben por constructor los **puertos de salida** (repositorios, `RelojPort`,
`UnidadDeTrabajoPort`) y nunca importan un adaptador.

---

## 4. Adaptadores

```mermaid
classDiagram
    class RepositorioAmbulanciasPort { <<interface>> }
    class RepositorioEmergenciasPort { <<interface>> }
    class RepositorioHospitalesPort { <<interface>> }
    class UnidadDeTrabajoPort { <<interface>> }
    class ObservadorEventosPort {
        <<interface>>
        +manejar(evento)
    }
    class RelojPort {
        <<interface>>
        +ahora() datetime
    }

    RepositorioAmbulanciasPort <|.. RepositorioAmbulanciasMemoria
    RepositorioEmergenciasPort <|.. RepositorioEmergenciasMemoria
    RepositorioHospitalesPort <|.. RepositorioHospitalesMemoria
    UnidadDeTrabajoPort <|.. UnidadDeTrabajoMemoria
    RepositorioAmbulanciasPort <|.. RepositorioAmbulanciasSqlite
    RepositorioEmergenciasPort <|.. RepositorioEmergenciasSqlite
    RepositorioHospitalesPort <|.. RepositorioHospitalesSqlite
    UnidadDeTrabajoPort <|.. UnidadDeTrabajoSqlite
    ObservadorEventosPort <|.. HospitalNotificadorAdapter
    ObservadorEventosPort <|.. AuditoriaLogAdapter
    RelojPort <|.. RelojSistemaAdapter

    note for RepositorioAmbulanciasMemoria "Guarda copias (deepcopy) para comportarse igual que SQLite. Los tests de contrato corren la misma bateria contra memoria y SQLite (LSP)."
    note for UnidadDeTrabajoSqlite "Transaccion re-entrante: solo el bloque mas externo hace BEGIN/COMMIT/ROLLBACK. En memoria es un no-op."
    note for HospitalNotificadorAdapter "Formatea con un diccionario TipoEvento a formateador, sin isinstance. Eventos sin formateador se ignoran (hospital) o se registran de forma generica (auditoria)."

    class APIFastAPI {
        <<adaptador primario>>
        +crear_app(sistema)
        +rutas_emergencias
        +rutas_ambulancias
        +rutas_hospitales
        +esquemas y respuestas pydantic
        +CODIGOS_HTTP
    }
    class Consola {
        <<adaptador primario>>
        +main()
    }
    class Sistema {
        <<composition root>>
        +registrar_emergencia
        +ciclo_ambulancia
        +cancelar_emergencia
        +reasignar_hospital
        +consultas
        +bus
    }
    APIFastAPI --> Sistema : app.state.sistema
    Consola --> Sistema
```

---

## 5. Diagramas de estados

### Ambulancia

```mermaid
stateDiagram-v2
    [*] --> DISPONIBLE
    DISPONIBLE --> EN_CAMINO : asignar
    EN_CAMINO --> EN_ESCENA : llegar_a_escena
    EN_ESCENA --> TRASLADANDO : iniciar_traslado
    EN_ESCENA --> DISPONIBLE : liberar (atendido en sitio)
    TRASLADANDO --> EN_HOSPITAL : llegar_a_hospital
    EN_HOSPITAL --> DISPONIBLE : liberar
    DISPONIBLE --> EN_MANTENIMIENTO : enviar_a_mantenimiento
    EN_MANTENIMIENTO --> DISPONIBLE : finalizar_mantenimiento
```

Efectos sobre la emergencia asignada: `llegar_a_hospital` la marca ATENDIDA; `liberar` desde
EN_HOSPITAL la cierra; `liberar` desde EN_ESCENA la marca ATENDIDA y la cierra, y devuelve la cama
reservada. Tras `liberar` y `finalizar_mantenimiento` se procesa la cola de pendientes.

### Emergencia

```mermaid
stateDiagram-v2
    [*] --> RECIBIDA
    RECIBIDA --> EN_ESPERA : poner_en_espera
    RECIBIDA --> ASIGNADA : asignar
    EN_ESPERA --> ASIGNADA : asignar (desde la cola)
    ASIGNADA --> ATENDIDA : marcar_atendida
    ATENDIDA --> CERRADA : cerrar
    RECIBIDA --> CANCELADA : cancelar
    EN_ESPERA --> CANCELADA : cancelar
    CERRADA --> [*]
    CANCELADA --> [*]
```

---

## 6. Secuencia de `POST /emergencias`

Registro de una emergencia de punta a punta, con la rama "hay ambulancia" y la rama "sin
unidades" (cola de espera).

```mermaid
sequenceDiagram
    autonumber
    actor C as Cliente HTTP
    participant R as rutas_emergencias
    participant D as DespachoService
    participant T as TriajeService
    participant CH as Cadena ReglaTriaje
    participant ES as EstrategiaDespacho
    participant H as AsignadorHospital
    participant U as UnidadDeTrabajoPort
    participant P as Repositorios
    participant B as BusEventos
    participant O as Observadores

    C->>R: POST /emergencias (JSON)
    R->>R: valida con pydantic y a_comando()
    R->>D: ejecutar(comando)
    D->>T: clasificar(gravedad, signos)
    alt gravedad manual
        T-->>D: ResultadoTriaje MANUAL
    else solo signos vitales
        T->>CH: evaluar(signos)
        CH-->>T: ResultadoTriaje AUTOMATICO
        T-->>D: ResultadoTriaje
    end
    D->>P: siguiente_id()
    D->>B: publicar(TriajeRealizado)
    B->>O: manejar(evento)
    D->>P: listar_disponibles()
    D->>ES: seleccionar_unidad(emergencia, disponibles)
    alt hay ambulancia
        D->>U: with uow (inicio)
        D->>D: ambulancia.despachar y emergencia.asignar
        D->>H: reservar(emergencia)
        H->>P: guarda hospital con cama reservada
        D->>P: guardar(ambulancia) y guardar(emergencia)
        D->>U: with uow (commit)
        D->>B: publicar(AmbulanciaDespachada)
        D->>H: anunciar(emergencia, destino)
        H->>B: HospitalAsignado o SinCapacidadHospitalaria
        B->>O: manejar(evento)
        D-->>R: ResultadoDespacho ASIGNADA
        R->>R: consulta la emergencia completa
        R-->>C: 201 Created
    else sin unidades
        D->>D: emergencia.poner_en_espera()
        D->>P: guardar(emergencia)
        D->>B: publicar(EmergenciaEnEspera con posicion)
        B->>O: manejar(evento)
        D-->>R: ResultadoDespacho EN_ESPERA
        R-->>C: 202 Accepted
    end
    Note over C,O: Si ocurre un ErrorDominio en cualquier punto, el manejador unico lo traduce: 404, 409 o 422 con cuerpo error y detalle.
```
