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
    estado TEXT NOT NULL DEFAULT 'pendiente'
        CHECK (estado IN ('pendiente', 'validado', 'rechazado'))
);

CREATE TABLE IF NOT EXISTS confirmaciones (
    entreno_id INTEGER NOT NULL REFERENCES evidencias(entreno_id),
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    PRIMARY KEY (entreno_id, usuario_id)
);

CREATE VIEW IF NOT EXISTS revision_grupal AS
WITH conteos AS (
    SELECT p.entreno_id,
           (SELECT COUNT(*) FROM usuarios u
            WHERE u.id <> e.usuario_id) AS necesarias,
           (SELECT COUNT(*)
            FROM confirmaciones c
            JOIN usuarios u ON u.id = c.usuario_id
            WHERE c.entreno_id = p.entreno_id
              AND c.usuario_id <> e.usuario_id) AS hechas
    FROM evidencias p
    JOIN entrenos e ON e.id = p.entreno_id
)
SELECT entreno_id, necesarias, hechas,
       CASE WHEN necesarias > 0 AND hechas = necesarias
            THEN 'validado' ELSE 'pendiente' END AS estado
FROM conteos;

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

CREATE VIEW IF NOT EXISTS estado_evidencias AS
SELECT r.entreno_id, r.necesarias, r.hechas,
       CASE WHEN a.entreno_id IS NOT NULL OR e.fin_ejercicio = 0
            THEN r.estado ELSE 'validado' END AS estado,
       (a.entreno_id IS NOT NULL OR e.fin_ejercicio = 0) AS requiere_revision,
       a.series_dominadas, a.series_flexiones, a.series_sentadillas
FROM revision_grupal r
JOIN entrenos e ON e.id = r.entreno_id
LEFT JOIN registros_atrasados a ON a.entreno_id = r.entreno_id;
