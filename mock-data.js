/**
 * mock-data.js
 * ---------------------------------------------------------
 * Datos en memoria que simulan lo que hoy vive en PostgreSQL
 * (ver database/schema.sql). Cuando el backend (FastAPI) esté
 * listo, cada array de aquí se reemplaza por un fetch() a su
 * endpoint correspondiente. Se deja marcado con TODO dónde iría
 * cada llamada real.
 *
 * TODO backend: GET /productos
 * TODO backend: GET /ordenes
 * TODO backend: GET /inventario
 * TODO backend: GET /historico
 * TODO backend: WebSocket /ws/peso  -> peso en vivo del ESP32
 */

const DB = {
  productos: [
    { id: 1, nombre: 'Maní',  presentacion: '25g', peso_objetivo_gr: 25.0, tolerancia_gr: 1.0 },
    { id: 2, nombre: 'Maní',  presentacion: '50g', peso_objetivo_gr: 50.0, tolerancia_gr: 1.5 },
    { id: 3, nombre: 'Pasas', presentacion: '25g', peso_objetivo_gr: 25.0, tolerancia_gr: 1.0 },
    { id: 4, nombre: 'Pasas', presentacion: '50g', peso_objetivo_gr: 50.0, tolerancia_gr: 1.5 },
  ],

  materiasPrimas: [
    { id: 1, nombre: 'Maní en grano', stock_disponible: 50.0, stock_minimo: 10.0, unidad: 'kg' },
    { id: 2, nombre: 'Pasas',         stock_disponible: 40.0, stock_minimo: 10.0, unidad: 'kg' },
    { id: 3, nombre: 'Fundas 25g',    stock_disponible: 500,  stock_minimo: 100,  unidad: 'unidad' },
    { id: 4, nombre: 'Fundas 50g',    stock_disponible: 8,    stock_minimo: 100,  unidad: 'unidad' }, // bajo a propósito para demo
  ],

  ordenes: [
    { id: 1, fecha: '2026-07-06', producto_id: 1, tamano_lote: 50, cantidad_solicitada: 50, estado: 'completada' },
    { id: 2, fecha: '2026-07-07', producto_id: 3, tamano_lote: 100, cantidad_solicitada: 100, estado: 'en_proceso' },
  ],

  historico: [
    { operador: 'Ana Torres', lote: 'L-2026-0001', objetivo: 25.0, real: 24.8, ok: true,  fecha: '2026-07-06 09:12' },
    { operador: 'Ana Torres', lote: 'L-2026-0001', objetivo: 25.0, real: 27.3, ok: false, fecha: '2026-07-06 09:13' },
    { operador: 'Luis Vera',  lote: 'L-2026-0002', objetivo: 50.0, real: 49.6, ok: true,  fecha: '2026-07-06 10:02' },
  ],

  siguienteIdOrden: 3,
};

function siguienteNumeroLote() {
  const n = DB.historico.length + 1;
  return `L-2026-${String(n).padStart(4, '0')}`;
}
