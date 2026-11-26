CREATE TABLE IF NOT EXISTS ambulancias (
    id TEXT PRIMARY KEY,
    tipo TEXT NOT NULL,
    latitud REAL NOT NULL,
    longitud REAL NOT NULL,
    estado TEXT NOT NULL,
    emergencia_asignada_id TEXT
);

CREATE TABLE IF NOT EXISTS emergencias (
    id TEXT PRIMARY KEY,
    paciente TEXT NOT NULL,
    latitud REAL NOT NULL,
    longitud REAL NOT NULL,
    gravedad TEXT NOT NULL,
    recibida_en TEXT NOT NULL,
    ambulancia_id TEXT,
    estado TEXT NOT NULL,
    asignada_en TEXT,
    cerrada_en TEXT,
    signos_vitales TEXT,            -- JSON
    motivo_triaje TEXT,
    origen_triaje TEXT,
    especialidad_requerida TEXT NOT NULL,
    hospital_destino_id TEXT,
    requiere_uci INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS hospitales (
    id TEXT PRIMARY KEY,
    nombre TEXT NOT NULL,
    latitud REAL NOT NULL,
    longitud REAL NOT NULL,
    especialidades TEXT NOT NULL,   -- JSON (lista ordenada)
    camas_disponibles INTEGER NOT NULL,
    camas_uci_disponibles INTEGER NOT NULL,
    capacidad_camas INTEGER NOT NULL,
    capacidad_uci INTEGER NOT NULL
);

-- Contadores persistentes (identificadores EMG-0001, ...): no se reutilizan nunca.
CREATE TABLE IF NOT EXISTS contadores (
    nombre TEXT PRIMARY KEY,
    valor INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_emergencias_estado ON emergencias (estado);
CREATE INDEX IF NOT EXISTS idx_ambulancias_estado ON ambulancias (estado);
