-- =========================================================
-- Esquema de base de datos
-- Sistema de Control y Administración de Producción
-- de Llenado de Productos Secos (maní / pasas)
-- Motor: PostgreSQL 14+
-- =========================================================

-- Limpieza (solo para desarrollo, no usar en producción)
DROP TABLE IF EXISTS alarmas_eventos CASCADE;
DROP TABLE IF EXISTS consumo_materia CASCADE;
DROP TABLE IF EXISTS historico_produccion CASCADE;
DROP TABLE IF EXISTS lotes CASCADE;
DROP TABLE IF EXISTS ordenes_produccion CASCADE;
DROP TABLE IF EXISTS materias_primas CASCADE;
DROP TABLE IF EXISTS productos CASCADE;
DROP TABLE IF EXISTS usuarios CASCADE;

-- =========================================================
-- Usuarios y roles
-- =========================================================
CREATE TABLE usuarios (
    id              SERIAL PRIMARY KEY,
    nombre          VARCHAR(100) NOT NULL,
    usuario         VARCHAR(50)  NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    rol             VARCHAR(30)  NOT NULL
                    CHECK (rol IN ('supervisor', 'gerente_produccion')),
    activo          BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMP NOT NULL DEFAULT now()
);

-- =========================================================
-- Productos (maní / pasas, presentaciones 25g y 50g)
-- =========================================================
CREATE TABLE productos (
    id                  SERIAL PRIMARY KEY,
    nombre              VARCHAR(100) NOT NULL,
    presentacion        VARCHAR(10)  NOT NULL
                        CHECK (presentacion IN ('25g', '50g')),
    peso_objetivo_gr    NUMERIC(6,2) NOT NULL,
    tolerancia_gr       NUMERIC(5,2) NOT NULL DEFAULT 1.0,
    activo              BOOLEAN NOT NULL DEFAULT TRUE
);

-- =========================================================
-- Inventario de materias primas
-- =========================================================
CREATE TABLE materias_primas (
    id                  SERIAL PRIMARY KEY,
    nombre              VARCHAR(100) NOT NULL,
    stock_disponible    NUMERIC(10,2) NOT NULL DEFAULT 0,
    unidad_medida       VARCHAR(10)  NOT NULL DEFAULT 'kg',
    stock_minimo        NUMERIC(10,2) NOT NULL DEFAULT 0
);

-- =========================================================
-- Órdenes de producción
-- =========================================================
CREATE TABLE ordenes_produccion (
    id                      SERIAL PRIMARY KEY,
    producto_id             INTEGER NOT NULL REFERENCES productos(id),
    fecha                   DATE NOT NULL DEFAULT CURRENT_DATE,
    tamano_lote             INTEGER NOT NULL CHECK (tamano_lote IN (50, 100)),
    cantidad_solicitada     INTEGER NOT NULL CHECK (cantidad_solicitada > 0),
    estado                  VARCHAR(20) NOT NULL DEFAULT 'pendiente'
                            CHECK (estado IN ('pendiente', 'en_proceso', 'completada', 'cancelada')),
    creada_por              INTEGER REFERENCES usuarios(id),
    creado_en               TIMESTAMP NOT NULL DEFAULT now()
);

CREATE INDEX idx_ordenes_estado ON ordenes_produccion(estado);

-- =========================================================
-- Lotes generados a partir de una orden
-- =========================================================
CREATE TABLE lotes (
    id                  SERIAL PRIMARY KEY,
    orden_id            INTEGER NOT NULL REFERENCES ordenes_produccion(id),
    producto_id         INTEGER NOT NULL REFERENCES productos(id),
    numero_lote         VARCHAR(30) NOT NULL UNIQUE,
    fecha_produccion    DATE NOT NULL DEFAULT CURRENT_DATE,
    fecha_caducidad     DATE NOT NULL,
    cantidad_producida  INTEGER NOT NULL DEFAULT 0,
    cantidad_rechazada  INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX idx_lotes_orden ON lotes(orden_id);

-- =========================================================
-- Histórico de cada llenado individual (trazabilidad)
-- =========================================================
CREATE TABLE historico_produccion (
    id                  SERIAL PRIMARY KEY,
    lote_id             INTEGER NOT NULL REFERENCES lotes(id),
    usuario_id          INTEGER REFERENCES usuarios(id),
    peso_objetivo_gr    NUMERIC(6,2) NOT NULL,
    peso_real_gr        NUMERIC(6,2) NOT NULL,
    dentro_tolerancia   BOOLEAN NOT NULL,
    fecha_hora          TIMESTAMP NOT NULL DEFAULT now()
);

CREATE INDEX idx_historico_lote ON historico_produccion(lote_id);
CREATE INDEX idx_historico_fecha ON historico_produccion(fecha_hora);

-- =========================================================
-- Consumo de materia prima por lote
-- =========================================================
CREATE TABLE consumo_materia (
    id                  SERIAL PRIMARY KEY,
    lote_id             INTEGER NOT NULL REFERENCES lotes(id),
    materia_id          INTEGER NOT NULL REFERENCES materias_primas(id),
    cantidad_usada      NUMERIC(10,3) NOT NULL
);

-- =========================================================
-- Alarmas / eventos del sistema
-- =========================================================
CREATE TABLE alarmas_eventos (
    id              SERIAL PRIMARY KEY,
    tipo            VARCHAR(30) NOT NULL
                    CHECK (tipo IN ('error_peso', 'stock_bajo', 'falla_sensor', 'falla_actuador', 'info')),
    descripcion     TEXT NOT NULL,
    lote_id         INTEGER REFERENCES lotes(id),
    fecha_hora      TIMESTAMP NOT NULL DEFAULT now()
);

-- =========================================================
-- Vistas de apoyo para el módulo de Reportes
-- =========================================================

-- Lotes llenados por día
CREATE OR REPLACE VIEW vista_lotes_por_dia AS
SELECT
    fecha_produccion,
    COUNT(*)                AS total_lotes,
    SUM(cantidad_producida) AS total_unidades_ok,
    SUM(cantidad_rechazada) AS total_unidades_rechazadas
FROM lotes
GROUP BY fecha_produccion
ORDER BY fecha_produccion DESC;

-- Porcentaje de error por lote
CREATE OR REPLACE VIEW vista_porcentaje_error AS
SELECT
    l.id,
    l.numero_lote,
    l.cantidad_producida,
    l.cantidad_rechazada,
    ROUND(
        (l.cantidad_rechazada::NUMERIC
        / NULLIF(l.cantidad_producida + l.cantidad_rechazada, 0)) * 100
    , 2) AS porcentaje_error
FROM lotes l;

-- Historial de producción por operador
CREATE OR REPLACE VIEW vista_historial_operador AS
SELECT
    u.nombre        AS operador,
    l.numero_lote,
    h.peso_objetivo_gr,
    h.peso_real_gr,
    h.dentro_tolerancia,
    h.fecha_hora
FROM historico_produccion h
JOIN usuarios u ON u.id = h.usuario_id
JOIN lotes l    ON l.id = h.lote_id
ORDER BY h.fecha_hora DESC;
