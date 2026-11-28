'use strict';

const $ = (id) => document.getElementById(id);
const state = { products: [], view: 'dashboard' };
const titles = { dashboard: 'Resumen general', products: 'Gestión de productos', movements: 'Entradas y salidas', alerts: 'Alertas de stock' };

function showMessage(message, isError = false) {
  const el = $('banner');
  el.textContent = message;
  el.classList.remove('hidden');
  el.classList.toggle('error', isError);
  window.clearTimeout(showMessage.timeout);
  showMessage.timeout = window.setTimeout(() => el.classList.add('hidden'), 5000);
}

async function api(path, options = {}) {
  const config = { credentials: 'same-origin', ...options };
  if (options.body !== undefined) config.headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  const response = await fetch('/api' + path, config);
  const payload = await response.json().catch(() => ({}));
  if (response.status === 401 && !path.startsWith('/auth/')) {
    displayLoggedOut();
    throw new Error('La sesión terminó. Inicia sesión nuevamente.');
  }
  if (!response.ok) throw new Error(payload.error || `Error HTTP ${response.status}`);
  return payload;
}

function createCell(tr, value) {
  const td = document.createElement('td');
  td.textContent = String(value ?? '');
  tr.appendChild(td);
  return td;
}

function statusCell(tr, alert) {
  const cell = tr.insertCell();
  const span = document.createElement('span');
  span.className = 'pill ' + (alert ? 'warn' : 'ok');
  span.textContent = alert ? 'Stock bajo' : 'Disponible';
  cell.appendChild(span);
}

function tableEmpty(tbody, text, columnCount) {
  tbody.replaceChildren();
  const tr = document.createElement('tr');
  const td = createCell(tr, text);
  td.colSpan = columnCount;
  tbody.appendChild(tr);
}

function fillProducts() {
  const dashboard = $('dashboardTable');
  const products = $('productsTable');
  dashboard.replaceChildren();
  products.replaceChildren();
  $('movementProduct').replaceChildren();
  if (!state.products.length) {
    tableEmpty(dashboard, 'No hay productos registrados', 5);
    tableEmpty(products, 'No hay productos registrados', 7);
    return;
  }
  for (const p of state.products) {
    const option = new Option(`${p.sku} · ${p.nombre} (${p.cantidad} disponibles)`, p.id);
    $('movementProduct').appendChild(option);
    const tr = document.createElement('tr');
    createCell(tr, p.sku); createCell(tr, p.nombre); createCell(tr, p.cantidad);
    createCell(tr, p.stock_minimo); statusCell(tr, p.alerta);
    dashboard.appendChild(tr);
    const detail = document.createElement('tr');
    createCell(detail, p.sku); createCell(detail, p.nombre);
    createCell(detail, '$' + Number(p.precio).toFixed(2));
    createCell(detail, p.cantidad); createCell(detail, p.stock_minimo);
    statusCell(detail, p.alerta);
    const button = document.createElement('button');
    button.className = 'small-action'; button.textContent = 'Editar';
    button.addEventListener('click', () => editProduct(p));
    detail.insertCell().appendChild(button);
    products.appendChild(detail);
  }
}

async function refresh() {
  const [products, summary, alerts, movements, health] = await Promise.all([
    api('/products'), api('/reports/summary'), api('/reports/low-stock'),
    api('/movements'), api('/health')
  ]);
  state.products = products.productos;
  $('statProducts').textContent = summary.productos;
  $('statUnits').textContent = summary.unidades;
  $('statAlerts').textContent = summary.alertas;
  $('statMoves').textContent = summary.movimientos;
  $('instanceInfo').textContent = 'API: ' + health.instancia;
  fillProducts();
  const alertBody = $('alertsTable');
  alertBody.replaceChildren();
  for (const a of alerts.alertas) {
    const tr = document.createElement('tr');
    createCell(tr, a.sku); createCell(tr, a.nombre); createCell(tr, a.cantidad);
    createCell(tr, a.stock_minimo); createCell(tr, Math.max(0, a.stock_minimo - a.cantidad));
    alertBody.appendChild(tr);
  }
  if (!alerts.alertas.length) tableEmpty(alertBody, 'No hay alertas de stock', 5);
  const moveBody = $('movementsTable');
  moveBody.replaceChildren();
  for (const m of movements.movimientos) {
    const tr = document.createElement('tr');
    const date = new Date(m.creado_en);
    createCell(tr, Number.isNaN(+date) ? m.creado_en : date.toLocaleString('es-PA'));
    createCell(tr, m.producto);
    createCell(tr, m.tipo === 'entrada' ? '↑ Entrada' : '↓ Salida');
    createCell(tr, m.cantidad); createCell(tr, m.existencia_anterior);
    createCell(tr, m.existencia_nueva); createCell(tr, m.usuario);
    moveBody.appendChild(tr);
  }
  if (!movements.movimientos.length) tableEmpty(moveBody, 'No hay movimientos registrados', 7);
}

async function editProduct(product) {
  const name = prompt('Nombre del producto:', product.nombre);
  if (name === null) return;
  const minimum = prompt('Stock mínimo:', String(product.stock_minimo));
  if (minimum === null) return;
  const price = prompt('Precio en USD:', String(product.precio));
  if (price === null) return;
  const minimumNumber = Number(minimum);
  const priceNumber = Number(price);
  if (!name.trim() || !Number.isInteger(minimumNumber) || minimumNumber < 0 || !Number.isFinite(priceNumber) || priceNumber < 0) {
    showMessage('Datos del producto inválidos.', true); return;
  }
  try {
    await api('/products/' + product.id, { method: 'PUT', body: JSON.stringify({ nombre: name, stock_minimo: minimumNumber, precio: priceNumber }) });
    showMessage('Producto actualizado'); await refresh();
  } catch (err) { showMessage(err.message, true); }
}

function displayLoggedOut() {
  $('appScreen').classList.add('hidden');
  $('loginScreen').classList.remove('hidden');
  $('loginPass').value = '';
}

async function displayLoggedIn(info) {
  $('loggedUser').textContent = info.usuario;
  $('appScreen').classList.remove('hidden');
  $('loginScreen').classList.add('hidden');
  try { await refresh(); } catch (err) { showMessage(err.message, true); }
}

function showView(name) {
  state.view = name;
  for (const el of document.querySelectorAll('.view')) el.classList.add('hidden');
  $(name + 'View').classList.remove('hidden');
  $('pageTitle').textContent = titles[name];
  for (const b of document.querySelectorAll('.nav')) b.classList.toggle('active', b.dataset.view === name);
}

document.querySelectorAll('.nav').forEach(b => b.addEventListener('click', () => showView(b.dataset.view)));
$('refreshBtn').addEventListener('click', async () => {
  try { await refresh(); showMessage('Información actualizada'); } catch (err) { showMessage(err.message, true); }
});
$('loginForm').addEventListener('submit', async (event) => {
  event.preventDefault();
  $('loginMessage').textContent = '';
  try {
    const info = await api('/auth/login', { method: 'POST', body: JSON.stringify({ usuario: $('loginUser').value, password: $('loginPass').value }) });
    await displayLoggedIn(info);
  } catch (err) { $('loginMessage').textContent = err.message; }
});
$('logoutBtn').addEventListener('click', async () => {
  try { await api('/auth/logout', { method: 'POST', body: JSON.stringify({}) }); } catch (err) { /* cerrar interfaz incluso si el servidor no responde */ }
  displayLoggedOut();
});
$('newProductBtn').addEventListener('click', () => $('productForm').classList.remove('hidden'));
$('cancelProduct').addEventListener('click', () => $('productForm').classList.add('hidden'));
$('productForm').addEventListener('submit', async (event) => {
  event.preventDefault();
  const form = new FormData(event.target);
  const data = Object.fromEntries(form.entries());
  data.cantidad = Number(data.cantidad);
  data.stock_minimo = Number(data.stock_minimo);
  data.precio = Number(data.precio);
  try {
    await api('/products', { method: 'POST', body: JSON.stringify(data) });
    event.target.reset(); $('productForm').classList.add('hidden');
    showMessage('Producto agregado correctamente'); await refresh();
  } catch (err) { showMessage(err.message, true); }
});
$('movementForm').addEventListener('submit', async (event) => {
  event.preventDefault();
  const form = new FormData(event.target);
  const data = Object.fromEntries(form.entries());
  data.cantidad = Number(data.cantidad);
  data.producto_id = Number(data.producto_id);
  try {
    const result = await api('/movements', { method: 'POST', body: JSON.stringify(data) });
    showMessage(`Movimiento registrado: ${result.anterior} → ${result.actual} unidades`);
    await refresh();
  } catch (err) { showMessage(err.message, true); }
});

(async () => {
  try {
    const info = await api('/auth/me');
    if (info.autenticado) await displayLoggedIn(info);
    else displayLoggedOut();
  } catch (_) { displayLoggedOut(); }
})();
