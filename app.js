/**
 * app.js
 * ---------------------------------------------------------
 * Lógica de la interfaz. Intenta usar la API real en
 * http://localhost:8000; si no responde (backend apagado),
 * cae de vuelta a los datos simulados de mock-data.js para
 * poder seguir viendo la demo sin el backend corriendo.
 */

const API_BASE = "http://localhost:8000";
const WS_URL = "ws://localhost:8000/ws/peso";
let socketPeso = null;

const CIRCUNFERENCIA = 2 * Math.PI * 86; // r=86 del gauge en el SVG

let estadoCiclo = {
  activo: false,
  productoId: null,
  pesoActual: 0,
  timer: null,
  completadas: 0,
  rechazadas: 0,
};

/* ---------------- Login ---------------- */
document.getElementById('form-login').addEventListener('submit', (e) => {
  e.preventDefault();
  const usuario = document.getElementById('login-usuario').value.trim() || 'invitado';
  const rol = document.getElementById('login-rol').value;

  document.getElementById('texto-usuario-nombre').textContent = usuario;
  document.getElementById('texto-usuario-rol').textContent =
    rol === 'supervisor' ? 'Supervisor' : 'Gerente de producción';
  document.getElementById('avatar-usuario').textContent =
    usuario.split(/[.\s]/).map(p => p[0]?.toUpperCase()).slice(0, 2).join('') || 'US';

  document.getElementById('pantalla-login').classList.add('oculto');
  document.getElementById('app').classList.remove('oculto');

  inicializarApp();
});

document.getElementById('boton-salir').addEventListener('click', () => {
  location.reload();
});

/* ---------------- Navegación ---------------- */
document.querySelectorAll('.nav-item').forEach(boton => {
  boton.addEventListener('click', () => {
    document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('activo'));
    boton.classList.add('activo');

    document.querySelectorAll('.vista').forEach(v => v.classList.add('oculto'));
    document.getElementById(`vista-${boton.dataset.vista}`).classList.remove('oculto');

    if (boton.dataset.vista === 'ordenes') cargarOrdenes();
    if (boton.dataset.vista === 'inventario') cargarInventario();
    if (boton.dataset.vista === 'reportes') cargarReportes();
  });
});

/* ---------------- Inicialización ---------------- */
function inicializarApp() {
  const selectProducto = document.getElementById('select-producto');
  selectProducto.innerHTML = DB.productos
    .map(p => `<option value="${p.id}">${p.nombre} ${p.presentacion}</option>`)
    .join('');
  selectProducto.addEventListener('change', actualizarParametrosProducto);
  actualizarParametrosProducto();

  document.getElementById('boton-iniciar').addEventListener('click', iniciarCiclo);
  document.getElementById('boton-detener').addEventListener('click', () => detenerCiclo('Detenido manualmente'));

  configurarModalOrdenes();
  cargarOrdenes();
  conectarWebSocketPeso();
}

/* ---------------- Conexión en vivo con el ESP32 (vía backend) ---------------- */
let intervaloPolling = null;

function conectarWebSocketPeso() {
  // Se cambió de WebSocket a "polling" (preguntar cada 500ms con fetch)
  // por ser más simple de depurar en la red local de la universidad.
  if (intervaloPolling) clearInterval(intervaloPolling);

  intervaloPolling = setInterval(async () => {
    try {
      const resp = await fetch(`${API_BASE}/peso-actual`);
      if (!resp.ok) throw new Error('Respuesta no OK');
      const data = await resp.json();

      const badge = document.getElementById('badge-conexion');
      if (data.conectado) {
        badge.textContent = '● ESP32 conectado (datos reales)';
        badge.style.color = 'var(--teal)';
        badge.style.background = 'var(--teal-fondo)';

        if (typeof data.peso === 'number') actualizarGauge(data.peso, 100);
        if (data.estado) reflejarEstadoESP32(data.estado);
      } else {
        badge.textContent = '● esperando datos del ESP32...';
      }
    } catch (e) {
      const badge = document.getElementById('badge-conexion');
      badge.textContent = '● simulado (sin backend disponible)';
      badge.style.color = '';
      badge.style.background = '';
    }
  }, 500);
}

function reflejarEstadoESP32(estado) {
  const estadoEl = document.getElementById('estado-maquina');
  const textoEl = document.getElementById('texto-estado');
  estadoEl.classList.remove('en-operacion', 'error');

  const mapa = {
    ESPERANDO: 'En espera',
    LLENANDO: 'En operación',
    VERIFICANDO: 'Verificando',
    COMPLETADO: 'Lote completado',
    ERROR: 'Error',
  };
  textoEl.textContent = mapa[estado] || estado;

  if (estado === 'LLENANDO' || estado === 'VERIFICANDO') estadoEl.classList.add('en-operacion');
  if (estado === 'ERROR') estadoEl.classList.add('error');
}

function productoActual() {
  const id = Number(document.getElementById('select-producto').value);
  return DB.productos.find(p => p.id === id);
}

function actualizarParametrosProducto() {
  const p = productoActual();
  document.getElementById('texto-peso-objetivo').textContent = `objetivo ${p.peso_objetivo_gr.toFixed(1)} g`;
  document.getElementById('param-producto').textContent = p.nombre;
  document.getElementById('param-presentacion').textContent = p.presentacion;
  document.getElementById('param-tolerancia').textContent = `± ${p.tolerancia_gr.toFixed(1)} g`;
  document.getElementById('param-completadas').textContent = estadoCiclo.completadas;
  document.getElementById('param-rechazadas').textContent = estadoCiclo.rechazadas;
}

/* ---------------- Gauge / ciclo de llenado (simulado) ---------------- */
function iniciarCiclo() {
  const producto = productoActual();
  estadoCiclo.activo = true;
  estadoCiclo.pesoActual = 0;
  document.getElementById('boton-iniciar').disabled = true;
  document.getElementById('boton-detener').disabled = false;
  document.getElementById('select-producto').disabled = true;

  const estadoEl = document.getElementById('estado-maquina');
  estadoEl.classList.remove('error');
  estadoEl.classList.add('en-operacion');
  document.getElementById('texto-estado').textContent = 'En operación';

  registrarEvento(`Ciclo iniciado: ${producto.nombre} ${producto.presentacion}`, 'ok');

  // --- Simulación local del sensor de peso (HX711 vía ESP32) ---
  // TODO backend: en lugar de este setInterval, abrir un WebSocket
  // al backend (que a su vez escucha el tópico MQTT del ESP32) y
  // actualizar pesoActual con cada mensaje recibido.
  estadoCiclo.timer = setInterval(() => {
    const objetivo = producto.peso_objetivo_gr;
    const incremento = objetivo * (0.06 + Math.random() * 0.05);
    estadoCiclo.pesoActual = Math.min(estadoCiclo.pesoActual + incremento, objetivo * 1.08);
    actualizarGauge(estadoCiclo.pesoActual, objetivo);

    if (estadoCiclo.pesoActual >= objetivo - producto.tolerancia_gr) {
      finalizarLlenado(producto);
    }
  }, 220);
}

function finalizarLlenado(producto) {
  clearInterval(estadoCiclo.timer);
  const dentroTolerancia = Math.abs(estadoCiclo.pesoActual - producto.peso_objetivo_gr) <= producto.tolerancia_gr;

  if (dentroTolerancia) {
    estadoCiclo.completadas++;
    registrarEvento(
      `Envase OK · ${estadoCiclo.pesoActual.toFixed(1)} g (objetivo ${producto.peso_objetivo_gr.toFixed(1)} g)`,
      'ok'
    );
  } else {
    estadoCiclo.rechazadas++;
    registrarEvento(
      `Envase RECHAZADO · ${estadoCiclo.pesoActual.toFixed(1)} g fuera de tolerancia`,
      'error'
    );
  }

  DB.historico.unshift({
    operador: document.getElementById('texto-usuario-nombre').textContent,
    lote: siguienteNumeroLote(),
    objetivo: producto.peso_objetivo_gr,
    real: Number(estadoCiclo.pesoActual.toFixed(1)),
    ok: dentroTolerancia,
    fecha: new Date().toISOString().slice(0, 16).replace('T', ' '),
  });

  document.getElementById('param-completadas').textContent = estadoCiclo.completadas;
  document.getElementById('param-rechazadas').textContent = estadoCiclo.rechazadas;

  detenerCiclo(null);
}

function detenerCiclo(motivoEvento) {
  clearInterval(estadoCiclo.timer);
  estadoCiclo.activo = false;
  document.getElementById('boton-iniciar').disabled = false;
  document.getElementById('boton-detener').disabled = true;
  document.getElementById('select-producto').disabled = false;

  const estadoEl = document.getElementById('estado-maquina');
  estadoEl.classList.remove('en-operacion', 'error');
  document.getElementById('texto-estado').textContent = 'En espera';

  actualizarGauge(0, productoActual().peso_objetivo_gr);
  if (motivoEvento) registrarEvento(motivoEvento, 'ok');
}

function actualizarGauge(pesoActual, objetivo) {
  const proporcion = Math.min(pesoActual / objetivo, 1);
  const offset = CIRCUNFERENCIA * (1 - proporcion);
  const circulo = document.getElementById('gauge-progreso');
  circulo.style.strokeDashoffset = offset;
  circulo.style.stroke = proporcion >= 1 ? 'var(--teal)' : 'var(--amber)';
  document.getElementById('texto-peso-actual').textContent = pesoActual.toFixed(1);
}

function registrarEvento(texto, tipo) {
  const lista = document.getElementById('lista-eventos');
  const vacio = lista.querySelector('.evento-vacio');
  if (vacio) vacio.remove();

  const li = document.createElement('li');
  li.className = `tipo-${tipo}`;
  const hora = new Date().toLocaleTimeString('es-EC', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  li.textContent = `[${hora}] ${texto}`;
  lista.prepend(li);
}

/* ---------------- Órdenes ---------------- */
async function cargarOrdenes() {
  let ordenes = DB.ordenes;
  try {
    const resp = await fetch(`${API_BASE}/ordenes`);
    if (resp.ok) ordenes = await resp.json();
  } catch (e) {
    console.warn('Backend no disponible, usando órdenes simuladas.', e);
  }

  const cuerpo = document.getElementById('cuerpo-tabla-ordenes');
  cuerpo.innerHTML = ordenes.map(o => {
    const producto = DB.productos.find(p => p.id === o.producto_id) || { nombre: '—', presentacion: '' };
    return `
      <tr>
        <td>${o.id}</td>
        <td>${o.fecha}</td>
        <td>${producto.nombre} ${producto.presentacion}</td>
        <td>${o.tamano_lote} u.</td>
        <td>${o.cantidad_solicitada}</td>
        <td><span class="pastilla ${o.estado}">${o.estado.replace('_', ' ')}</span></td>
      </tr>`;
  }).join('');
}

function configurarModalOrdenes() {
  const modal = document.getElementById('modal-orden');
  const selectProducto = document.getElementById('orden-producto');
  selectProducto.innerHTML = DB.productos
    .map(p => `<option value="${p.id}">${p.nombre} ${p.presentacion}</option>`)
    .join('');

  document.getElementById('boton-nueva-orden').addEventListener('click', () => modal.classList.remove('oculto'));
  document.getElementById('boton-cancelar-orden').addEventListener('click', () => modal.classList.add('oculto'));

  document.getElementById('form-orden').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      producto_id: Number(selectProducto.value),
      tamano_lote: Number(document.getElementById('orden-tamano').value),
      cantidad_solicitada: Number(document.getElementById('orden-cantidad').value),
    };

    try {
      const resp = await fetch(`${API_BASE}/ordenes`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (!resp.ok) throw new Error('Respuesta no OK del backend');
    } catch (err) {
      console.warn('Backend no disponible, guardando la orden solo en memoria local.', err);
      DB.ordenes.unshift({
        id: DB.siguienteIdOrden++,
        fecha: new Date().toISOString().slice(0, 10),
        estado: 'pendiente',
        ...payload,
      });
    }

    modal.classList.add('oculto');
    e.target.reset();
    cargarOrdenes();
  });
}

/* ---------------- Inventario ---------------- */
async function cargarInventario() {
  let materias = DB.materiasPrimas;
  try {
    const resp = await fetch(`${API_BASE}/inventario`);
    if (resp.ok) {
      const datos = await resp.json();
      materias = datos.map(m => ({
        nombre: m.nombre,
        stock_disponible: m.stock_disponible,
        stock_minimo: m.stock_minimo,
        unidad: m.unidad_medida,
      }));
    }
  } catch (e) {
    console.warn('Backend no disponible, usando inventario simulado.', e);
  }

  const cuerpo = document.getElementById('cuerpo-tabla-inventario');
  cuerpo.innerHTML = materias.map(m => {
    const bajo = m.stock_disponible <= m.stock_minimo;
    return `
      <tr>
        <td>${m.nombre}</td>
        <td>${m.stock_disponible} ${m.unidad}</td>
        <td>${m.stock_minimo} ${m.unidad}</td>
        <td><span class="pastilla ${bajo ? 'bajo' : 'ok'}">${bajo ? 'Stock bajo' : 'Suficiente'}</span></td>
      </tr>`;
  }).join('');
}

/* ---------------- Reportes ---------------- */
async function cargarReportes() {
  let historico = DB.historico;
  let lotesPorDia = null;

  try {
    const [respHistorial, respLotes] = await Promise.all([
      fetch(`${API_BASE}/reportes/historial`),
      fetch(`${API_BASE}/reportes/lotes-por-dia`),
    ]);
    if (respHistorial.ok) {
      const datos = await respHistorial.json();
      historico = datos.map(h => ({
        operador: h.operador || '—',
        lote: h.numero_lote,
        objetivo: Number(h.peso_objetivo_gr),
        real: Number(h.peso_real_gr),
        ok: h.dentro_tolerancia,
        fecha: h.fecha_hora,
      }));
    }
    if (respLotes.ok) lotesPorDia = await respLotes.json();
  } catch (e) {
    console.warn('Backend no disponible, usando reportes simulados.', e);
  }

  const hoy = new Date().toISOString().slice(0, 10);
  const lotesHoy = lotesPorDia
    ? (lotesPorDia.find(l => String(l.fecha_produccion).startsWith(hoy))?.total_lotes || 0)
    : DB.ordenes.filter(o => o.fecha === hoy).length;

  const totalOk = historico.filter(h => h.ok).length;
  const totalRegistros = historico.length || 1;
  const porcentajeError = (((totalRegistros - totalOk) / totalRegistros) * 100).toFixed(1);

  document.getElementById('metrica-lotes-hoy').textContent = lotesHoy;
  document.getElementById('metrica-porcentaje-error').textContent = `${porcentajeError}%`;
  document.getElementById('metrica-unidades-ok').textContent = totalOk;

  const cuerpo = document.getElementById('cuerpo-tabla-historial');
  cuerpo.innerHTML = historico.map(h => `
    <tr>
      <td>${h.operador}</td>
      <td>${h.lote}</td>
      <td>${h.objetivo.toFixed(1)} g</td>
      <td>${h.real.toFixed(1)} g</td>
      <td><span class="pastilla ${h.ok ? 'ok' : 'bajo'}">${h.ok ? 'Conforme' : 'Rechazado'}</span></td>
      <td>${h.fecha}</td>
    </tr>`).join('');
}
