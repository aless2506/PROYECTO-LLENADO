# Sistema de control de llenado — Base de datos y Frontend

Proyecto de Sistemas Operativos: control de llenado de maní y pasas (25g / 50g).
Simulación de campo hecha en Wokwi (ESP32 + FreeRTOS). Este paquete cubre las
dos piezas que faltaban: **base de datos** y **frontend**.

## 1. Base de datos (PostgreSQL)

Archivos en `database/`:

- `schema.sql` — crea todas las tablas (usuarios, productos, materias primas,
  órdenes de producción, lotes, histórico de producción, consumo de materia,
  alarmas) más 3 vistas para reportes.
- `seed.sql` — datos de ejemplo (usuarios, productos maní/pasas 25g-50g,
  inventario inicial, una orden de ejemplo).

### Cómo crearla

```bash
# 1. Crear la base de datos (una sola vez)
createdb control_llenado

# 2. Cargar el esquema
psql -d control_llenado -f database/schema.sql

# 3. (Opcional) cargar datos de ejemplo
psql -d control_llenado -f database/seed.sql
```

Si usas pgAdmin en vez de la terminal: crea la base `control_llenado` y luego
usa "Query Tool" para pegar y ejecutar el contenido de cada archivo, en ese
orden.

## 2. Frontend

Archivos en `frontend/`: HTML + CSS + JavaScript puro, **sin frameworks ni
paso de compilación**, para que puedas abrirlo directo en VS Code.

```
frontend/
  index.html        -> login + las 4 pantallas (dashboard, órdenes, inventario, reportes)
  css/style.css      -> estilos (tema oscuro tipo panel de control industrial)
  js/mock-data.js    -> datos simulados (hacen las veces de la base de datos, por ahora)
  js/app.js          -> toda la lógica de la interfaz
```

### Cómo verlo en VS Code

1. Abre la carpeta `frontend/` en VS Code.
2. Instala la extensión **Live Server** (Ritwick Dey) si no la tienes.
3. Clic derecho sobre `index.html` → **Open with Live Server**.
4. Inicia sesión con cualquier usuario (es solo una demo local, no valida
   contra la base de datos todavía).

También funciona sin extensión, con:
```bash
cd frontend
python -m http.server 5500
```
y abriendo `http://localhost:5500` en el navegador.

### Qué hace ahora mismo (todo simulado, sin backend)

- **Dashboard**: selecciona un producto, presiona "Iniciar ciclo" y el
  medidor circular sube como si el ESP32 estuviera enviando el peso en
  tiempo real; al llegar a la tolerancia, marca el envase como conforme o
  rechazado y lo registra en el log de eventos.
- **Órdenes**: lista las órdenes y permite crear una nueva (producto, tamaño
  de lote 50/100, cantidad).
- **Inventario**: muestra el stock de materias primas y marca en rojo lo que
  está bajo el mínimo.
- **Reportes**: métricas del día y el historial de llenados por operador.

### Cómo conectarlo al backend cuando exista

Cada punto de integración está marcado con `TODO backend:` dentro de
`js/app.js` y `js/mock-data.js`. En resumen, cuando tengan el backend en
Python (FastAPI):

| Función en app.js | Reemplazar por |
|---|---|
| `iniciarCiclo()` (usa `setInterval`) | Abrir un WebSocket a `/ws/peso` y actualizar `pesoActual` con cada mensaje que el backend reciba del ESP32 vía MQTT |
| `cargarOrdenes()` | `fetch('/ordenes')` |
| `configurarModalOrdenes()` → submit | `fetch('/ordenes', { method: 'POST', body: JSON.stringify(nuevaOrden) })` |
| `cargarInventario()` | `fetch('/inventario')` |
| `cargarReportes()` | `fetch('/reportes/resumen')` y `fetch('/reportes/historial')` |

## 3. Siguiente paso natural

El backend en FastAPI que una el ESP32 (MQTT) con PostgreSQL y sirva estos
mismos endpoints al frontend. Si quieres, lo armamos en la siguiente sesión.
