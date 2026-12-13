CREATE TABLE IF NOT EXISTS configuracion (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    secreto TEXT NOT NULL,
    invitacion TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE,
    clave TEXT NOT NULL,
    organizador INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS medidas (
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    mes TEXT NOT NULL,
    peso REAL NOT NULL,
    estatura REAL NOT NULL,
    PRIMARY KEY (usuario_id, mes)
);

CREATE TABLE IF NOT EXISTS entrenos (
    id INTEGER PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    dia TEXT NOT NULL,
    fin_ejercicio REAL NOT NULL,
    fin_descanso REAL NOT NULL DEFAULT 0,
    rondas INTEGER NOT NULL DEFAULT 0,
    codigo TEXT NOT NULL,
    UNIQUE (usuario_id, dia)
);

CREATE TABLE IF NOT EXISTS evidencias (
    entreno_id INTEGER PRIMARY KEY REFERENCES entrenos(id),
    origen TEXT NOT NULL CHECK (origen IN ('apple', 'garmin', 'foto')),
    imagen BLOB NOT NULL,
    huella TEXT NOT NULL UNIQUE,
    estado TEXT NOT NULL DEFAULT 'validado'
        CHECK (estado IN ('pendiente', 'validado', 'rechazado'))
);

CREATE TABLE IF NOT EXISTS rondas_dominadas (
    entreno_id INTEGER NOT NULL REFERENCES entrenos(id),
    numero INTEGER NOT NULL CHECK (numero > 0),
    tipo TEXT NOT NULL CHECK (tipo IN ('normal', 'apoyo')),
    PRIMARY KEY (entreno_id, numero)
);

CREATE VIEW IF NOT EXISTS resumen_dominadas AS
SELECT e.id AS entreno_id,
       COUNT(CASE WHEN d.tipo = 'normal' THEN 1 END) AS normales,
       COUNT(CASE WHEN d.tipo = 'apoyo' THEN 1 END) AS con_apoyo,
       e.rondas - COUNT(d.numero) AS sin_detalle
FROM entrenos e
LEFT JOIN rondas_dominadas d ON d.entreno_id = e.id
GROUP BY e.id, e.rondas;

CREATE TABLE IF NOT EXISTS registros_atrasados (
    entreno_id INTEGER PRIMARY KEY
        REFERENCES evidencias(entreno_id) ON DELETE CASCADE,
    series_dominadas INTEGER NOT NULL CHECK (series_dominadas >= 0),
    series_flexiones INTEGER NOT NULL CHECK (series_flexiones >= 0),
    series_sentadillas INTEGER NOT NULL CHECK (series_sentadillas >= 0)
);

CREATE VIEW IF NOT EXISTS evidencias_registradas AS
SELECT p.entreno_id, p.origen, 'validado' AS estado,
       a.series_dominadas, a.series_flexiones, a.series_sentadillas
FROM evidencias p
LEFT JOIN registros_atrasados a ON a.entreno_id = p.entreno_id;

CREATE TABLE IF NOT EXISTS participantes_reporte (
    usuario_id INTEGER PRIMARY KEY REFERENCES usuarios(id)
);

CREATE TABLE IF NOT EXISTS ajustes_reporte (
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    dia TEXT NOT NULL,
    estado TEXT CHECK (estado IN ('cumplio', 'falto', 'justificado')),
    pago_en REAL,
    PRIMARY KEY (usuario_id, dia)
);

CREATE TABLE IF NOT EXISTS comprobantes_pago (
    usuario_id INTEGER NOT NULL,
    dia TEXT NOT NULL,
    adjuntado_por INTEGER NOT NULL REFERENCES usuarios(id),
    imagen BLOB NOT NULL,
    PRIMARY KEY (usuario_id, dia),
    FOREIGN KEY (usuario_id, dia)
        REFERENCES ajustes_reporte(usuario_id, dia) ON DELETE CASCADE
);
