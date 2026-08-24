-- =========================================================
-- Datos de ejemplo para desarrollo y pruebas
-- Ejecutar después de schema.sql
-- =========================================================

-- Usuarios (password_hash de ejemplo -- reemplazar por hash real, ej. bcrypt)
INSERT INTO usuarios (nombre, usuario, password_hash, rol) VALUES
('Ana Torres',   'ana.torres',   '$2b$12$reemplazar_por_hash_real', 'supervisor'),
('Luis Vera',    'luis.vera',    '$2b$12$reemplazar_por_hash_real', 'gerente_produccion');

-- Productos: maní y pasas, presentaciones 25g y 50g
INSERT INTO productos (nombre, presentacion, peso_objetivo_gr, tolerancia_gr) VALUES
('Maní',  '25g', 25.0, 1.0),
('Maní',  '50g', 50.0, 1.5),
('Pasas', '25g', 25.0, 1.0),
('Pasas', '50g', 50.0, 1.5);

-- Inventario de materias primas
INSERT INTO materias_primas (nombre, stock_disponible, unidad_medida, stock_minimo) VALUES
('Maní en grano',  50.00, 'kg', 10.00),
('Pasas',          40.00, 'kg', 10.00),
('Fundas 25g',     500,   'unidad', 100),
('Fundas 50g',     500,   'unidad', 100);

-- Orden de producción de ejemplo (lote de 50 unidades de Maní 25g)
INSERT INTO ordenes_produccion (producto_id, tamano_lote, cantidad_solicitada, estado, creada_por)
VALUES (1, 50, 50, 'pendiente', 1);
