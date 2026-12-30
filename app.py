import hmac
import json
import math
import random
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import altair as alt
from html import escape
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from sqlalchemy import create_engine, text

st.set_page_config(page_title="Patrimonio", page_icon="◆", layout="wide")

MONEDA = "MXN"
CATEGORIAS = ["Comida", "Transporte", "Servicios", "Salud", "Escuela",
              "Ocio", "Ropa", "Hogar", "Otros"]
CATEGORIAS_INGRESO = ["Salario", "Bono", "Trabajo extra", "Comisión", "Venta",
                      "Regalo", "Reembolso", "Otros ingresos"]
TIPOS_CUENTA = ["Débito", "Efectivo", "Otro"]

# Reparto automático por defecto (el resto va a deudas)
PLAN_BASE = [("Despensa", 30.0), ("Transporte y servicios", 15.0),
             ("Ahorro", 10.0), ("Gustos personales", 5.0)]
BUCKETS = [n for n, _ in PLAN_BASE]   # categorías del presupuesto
META = {"Ahorro"}                      # categorías donde gastar más es bueno

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado",
        "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

# ---------- Estilo ----------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500;600&family=Inter:wght@300;400;500;600&display=swap');

:root {
  --gold: #C9A961;
  --gold-soft: rgba(201,169,97,.35);
  --ink: #0A0B0F;
  --panel: #12141A;
  --panel-2: #181B23;
  --line: rgba(201,169,97,.18);
  --text: #ECE8DF;
  --muted: #8B8A86;
  --neg: #C46B6B;
}

html, body, .stApp { font-family: 'Inter', sans-serif; }
.stApp {
  background:
    radial-gradient(1100px 550px at 85% -10%, rgba(201,169,97,.08), transparent 60%),
    var(--ink);
}
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2.5rem; max-width: 1100px; }

h1, h2, h3 {
  font-family: 'Cormorant Garamond', serif !important;
  font-weight: 500 !important;
  letter-spacing: .01em;
}

/* Sidebar */
[data-testid="stSidebar"] {
  background: #0D0F14;
  border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] label p {
  letter-spacing: .14em;
  font-size: .74rem;
  text-transform: uppercase;
}
.brand {
  font-family: 'Cormorant Garamond', serif;
  font-size: 1.7rem;
  letter-spacing: .32em;
  color: var(--gold);
  margin-top: .5rem;
}
.brand-sub {
  font-size: .62rem;
  letter-spacing: .4em;
  text-transform: uppercase;
  color: var(--muted);
  margin-bottom: 1.5rem;
}

/* Encabezados de página */
.eyebrow {
  font-size: .7rem;
  letter-spacing: .32em;
  text-transform: uppercase;
  color: var(--gold);
  margin-bottom: .3rem;
}
.title {
  font-family: 'Cormorant Garamond', serif;
  font-size: 2.6rem;
  font-weight: 500;
  color: var(--text);
  line-height: 1.1;
}
.rule {
  height: 1px;
  background: linear-gradient(90deg, var(--gold), transparent 70%);
  margin: 1rem 0 2rem 0;
}
.section {
  font-size: .72rem;
  letter-spacing: .28em;
  text-transform: uppercase;
  color: var(--muted);
  margin: 2.2rem 0 1rem 0;
}

/* Cifra principal */
.hero {
  border: 1px solid var(--line);
  background: linear-gradient(135deg, #151821 0%, #0E1015 100%);
  padding: 2.2rem 2rem;
  border-radius: 4px;
  position: relative;
}
.hero::before {
  content: "";
  position: absolute; top: 0; left: 0;
  width: 64px; height: 2px;
  background: var(--gold);
}
.hero-label {
  font-size: .7rem;
  letter-spacing: .3em;
  text-transform: uppercase;
  color: var(--muted);
}
.hero-amount {
  font-family: 'Cormorant Garamond', serif;
  font-size: 3.6rem;
  font-weight: 500;
  color: var(--gold);
  line-height: 1.15;
  margin-top: .4rem;
}
.hero-amount.neg { color: var(--neg); }
.cur {
  font-family: 'Inter', sans-serif;
  font-size: .8rem;
  letter-spacing: .2em;
  color: var(--muted);
}

/* Tarjetas */
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
  gap: 1rem;
}
.card {
  border: 1px solid var(--line);
  background: var(--panel);
  padding: 1.3rem 1.4rem;
  border-radius: 4px;
  transition: border-color .25s, transform .25s;
}
.card:hover { border-color: var(--gold-soft); transform: translateY(-2px); }
.card-type {
  font-size: .62rem;
  letter-spacing: .28em;
  text-transform: uppercase;
  color: var(--gold);
}
.card-name {
  font-size: .95rem;
  color: var(--text);
  margin: .5rem 0 .9rem 0;
  font-weight: 300;
}
.card-amount {
  font-family: 'Cormorant Garamond', serif;
  font-size: 2rem;
  font-weight: 500;
  color: var(--text);
}
.card-amount.neg { color: var(--neg); }

/* Tarjetas de presupuesto con barra de avance */
.clabel {
  font-size: .6rem;
  letter-spacing: .24em;
  text-transform: uppercase;
  color: var(--muted);
  margin: -.4rem 0 .15rem 0;
}
.pbar {
  height: 4px;
  background: rgba(201,169,97,.15);
  border-radius: 2px;
  margin: .9rem 0 .6rem 0;
  overflow: hidden;
}
.pfill {
  height: 100%;
  background: var(--gold);
  border-radius: 2px;
  transform-origin: left;
  animation: lineGrow 1s cubic-bezier(.2,.7,.2,1) both;
}
.pfill.over { background: var(--neg); }
.pmeta {
  display: flex;
  justify-content: space-between;
  gap: .5rem;
  font-size: .72rem;
  color: var(--muted);
}

/* Formularios */
[data-testid="stForm"] {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 4px;
  padding: 1.5rem;
}
.stTextInput input, .stNumberInput input, .stDateInput input,
div[data-baseweb="select"] > div {
  background: var(--panel-2) !important;
  border: 1px solid var(--line) !important;
  border-radius: 2px !important;
}
.stButton > button, .stFormSubmitButton > button {
  background: transparent;
  color: var(--gold);
  border: 1px solid var(--gold-soft);
  border-radius: 2px;
  letter-spacing: .16em;
  text-transform: uppercase;
  font-size: .72rem;
  padding: .65rem 1.6rem;
  transition: all .2s;
}
.stButton > button:hover, .stFormSubmitButton > button:hover {
  background: var(--gold);
  color: var(--ink);
  border-color: var(--gold);
}

/* Pestañas */
.stTabs [data-baseweb="tab"] {
  letter-spacing: .14em;
  text-transform: uppercase;
  font-size: .74rem;
}
.stTabs [data-baseweb="tab-highlight"] { background: var(--gold); }

/* Tabla */
[data-testid="stDataFrame"] {
  border: 1px solid var(--line);
  border-radius: 4px;
}

@media (max-width: 640px) {
  .title { font-size: 2rem; }
  .hero-amount { font-size: 2.6rem; }
}
/* ================= ANIMACIONES ================= */
@keyframes fadeUp {
  from { opacity: 0; transform: translateY(18px); }
  to   { opacity: 1; transform: none; }
}
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
@keyframes slideIn {
  from { opacity: 0; transform: translateX(-16px); }
  to   { opacity: 1; transform: none; }
}
@keyframes lineGrow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes shine {
  0%   { transform: translateX(-120%); }
  60%, 100% { transform: translateX(380%); }
}
@keyframes glowPulse {
  0%, 100% { text-shadow: 0 0 0 rgba(201,169,97,0); }
  50%      { text-shadow: 0 0 26px rgba(201,169,97,.38); }
}

/* Página */
.block-container { animation: fadeIn .5s ease both; }
.eyebrow { animation: fadeUp .6s cubic-bezier(.2,.7,.2,1) both; }
.title   { animation: fadeUp .7s cubic-bezier(.2,.7,.2,1) .08s both; }
.rule    { transform-origin: left;
           animation: lineGrow 1s cubic-bezier(.2,.7,.2,1) .2s both; }
.section { animation: fadeUp .6s cubic-bezier(.2,.7,.2,1) both; }
[data-testid="stForm"] { animation: fadeUp .6s cubic-bezier(.2,.7,.2,1) both; }

/* Cifra principal: entrada, brillo que la cruza y resplandor */
.hero { overflow: hidden;
        animation: fadeUp .8s cubic-bezier(.2,.7,.2,1) .1s both; }
.hero::after {
  content: ""; position: absolute; top: 0; left: 0;
  width: 30%; height: 100%; pointer-events: none;
  background: linear-gradient(100deg, transparent,
              rgba(201,169,97,.10), transparent);
  transform: translateX(-120%);
  animation: shine 6s ease-in-out 1.5s infinite;
}
.hero-amount { animation: glowPulse 4.5s ease-in-out infinite; }

/* Tarjetas: entrada escalonada + hover con destello dorado */
.card {
  position: relative; overflow: hidden;
  animation: fadeUp .65s cubic-bezier(.2,.7,.2,1) both;
  transition: transform .35s cubic-bezier(.2,.7,.2,1),
              border-color .35s, box-shadow .35s, background .35s;
}
.grid .card:nth-child(1) { animation-delay: .05s; }
.grid .card:nth-child(2) { animation-delay: .12s; }
.grid .card:nth-child(3) { animation-delay: .19s; }
.grid .card:nth-child(4) { animation-delay: .26s; }
.grid .card:nth-child(5) { animation-delay: .33s; }
.grid .card:nth-child(6) { animation-delay: .40s; }
.grid .card:nth-child(7) { animation-delay: .47s; }
.grid .card:nth-child(8) { animation-delay: .54s; }

.card::after {
  content: ""; position: absolute; left: 0; bottom: 0;
  width: 100%; height: 2px;
  background: linear-gradient(90deg, var(--gold), transparent);
  transform: scaleX(0); transform-origin: left;
  transition: transform .5s cubic-bezier(.2,.7,.2,1);
}
.card:hover {
  transform: translateY(-6px);
  border-color: var(--gold-soft);
  background: var(--panel-2);
  box-shadow: 0 18px 40px -18px rgba(201,169,97,.38),
              0 0 0 1px rgba(201,169,97,.08);
}
.card:hover::after { transform: scaleX(1); }
.card-amount { transition: color .3s; }
.card:hover .card-amount { color: var(--gold); }
.card:hover .card-amount.neg { color: var(--neg); }

/* Menú lateral */
[data-testid="stSidebar"] [role="radiogroup"] { gap: .3rem; }
[data-testid="stSidebar"] [role="radiogroup"] label {
  position: relative; overflow: hidden; cursor: pointer;
  padding: .75rem 1rem; border-radius: 2px;
  border-left: 2px solid transparent;
  transition: all .3s cubic-bezier(.2,.7,.2,1);
  animation: slideIn .5s cubic-bezier(.2,.7,.2,1) both;
}
[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(1) { animation-delay: .05s; }
[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(2) { animation-delay: .12s; }
[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(3) { animation-delay: .19s; }
[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(4) { animation-delay: .26s; }
[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(5) { animation-delay: .33s; }
[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(6) { animation-delay: .40s; }
[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(7) { animation-delay: .47s; }

/* Oculta el circulito del radio */
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child {
  display: none;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {
  background: rgba(201,169,97,.07);
  border-left-color: var(--gold-soft);
  padding-left: 1.4rem;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background: linear-gradient(90deg, rgba(201,169,97,.18), transparent);
  border-left-color: var(--gold);
  padding-left: 1.4rem;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {
  color: var(--gold);
}

/* Botones y marca */
.stButton > button, .stFormSubmitButton > button {
  transition: all .3s cubic-bezier(.2,.7,.2,1);
}
.stButton > button:hover, .stFormSubmitButton > button:hover {
  transform: translateY(-2px);
  box-shadow: 0 10px 26px -10px rgba(201,169,97,.55);
}
.brand { animation: glowPulse 5s ease-in-out infinite; }

/* Accesibilidad: respeta a quien desactiva animaciones en su sistema */
@media (prefers-reduced-motion: reduce) {
  * { animation: none !important; transition: none !important; }
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# Estilo extra solo para la pantalla siempre encendida
CSS_PANTALLA = """
<style>
header[data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stDecoration"], [data-testid="stStatusWidget"], footer {
  display: none !important;
}
* { animation: none !important; transition: none !important; }
.block-container {
  padding-top: 1rem !important; padding-bottom: 1rem !important;
  max-width: 1280px !important;
}
.section { margin: 1.1rem 0 .6rem 0; }
.hero { padding: 1.2rem 1.6rem; }
.hero-amount { font-size: 3.2rem; }
.grid { grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: .7rem; }
.card { padding: .9rem 1rem; }
.card-name { margin: .3rem 0 .5rem 0; }
.card-amount { font-size: 1.5rem; }
.mini-head {
  color: var(--muted); font-size: .8rem; letter-spacing: .12em;
  text-transform: uppercase; margin-bottom: .5rem;
}
.mini-head b { color: var(--gold); font-weight: 500; }
.mini-row {
  display: grid; grid-template-columns: 1.2fr 1.6fr .9fr; gap: .9rem;
  align-items: center; padding: .5rem 0; border-bottom: 1px solid var(--line);
}
.mini-row.two { grid-template-columns: 1fr auto; }
.mini-name { color: var(--text); font-size: .95rem; font-weight: 300; }
.mini-val { text-align: right; font-size: .85rem; color: var(--gold); }
.mini-val.neg { color: var(--neg); }
.mini .pbar { margin: 0; }
</style>
"""

RELOJ_HTML = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500&family=Inter:wght@300;400&display=swap');
html, body { margin: 0; background: transparent; color: #ECE8DF;
  font-family: 'Inter', sans-serif; }
.wrap { padding: 6px 2px; }
#hora { font-family: 'Cormorant Garamond', serif; font-size: 84px;
  line-height: 1; color: #C9A961; font-weight: 500; letter-spacing: .02em; }
#fecha { margin-top: 10px; font-size: 13px; letter-spacing: .3em;
  text-transform: uppercase; color: #8B8A86; }
</style>
<div class="wrap"><div id="hora">__HORA__</div><div id="fecha">__FECHA__</div></div>
<script>
function tick() {
  var d = new Date();
  document.getElementById('hora').textContent =
    d.toLocaleTimeString('es-MX', {hour: '2-digit', minute: '2-digit', hour12: false});
  document.getElementById('fecha').textContent =
    d.toLocaleDateString('es-MX', {weekday: 'long', day: 'numeric', month: 'long'});
}
tick();
setInterval(tick, 1000);
</script>
"""

# Al tocar la pantalla: pasa a pantalla completa y pide que no se apague.
# Además recarga la página cada 12 horas por si se cayó la conexión.
RELOAD_HTML = """
<script>
(function () {
  var P;
  try { P = window.parent; var _t = P.document; } catch (e) { return; }

  setTimeout(function () {
    try { P.location.reload(); } catch (e) {}
  }, 12 * 60 * 60 * 1000);

  if (P.__pantallaBound) return;
  P.__pantallaBound = true;

  function pedirWake() {
    try {
      if (P.navigator.wakeLock && P.document.visibilityState === 'visible') {
        P.navigator.wakeLock.request('screen').catch(function () {});
      }
    } catch (e) {}
  }

  P.document.addEventListener('visibilitychange', function () {
    if (P.document.visibilityState === 'visible') pedirWake();
  });

  P.document.addEventListener('click', function () {
    var el = P.document.documentElement;
    try {
      if (!P.document.fullscreenElement && el.requestFullscreen) {
        el.requestFullscreen().catch(function () {});
      }
    } catch (e) {}
    pedirWake();
  });
})();
</script>
"""

RULETA_HTML = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400&display=swap');
html, body { margin: 0; background: transparent; color: #ECE8DF;
  font-family: 'Inter', sans-serif; }
.box { display: flex; flex-direction: column; align-items: center; }
svg { width: 100%; max-width: 380px; height: auto; overflow: visible; }
#msg { margin-top: 4px; min-height: 24px; font-size: 13px;
  letter-spacing: .28em; text-transform: uppercase; color: #C9A961;
  opacity: 0; transition: opacity .6s; text-align: center; }
</style>
<div class="box">
  <svg viewBox="0 0 400 400">
    <g id="rueda"></g>
    <circle cx="200" cy="200" r="22" fill="#C9A961"></circle>
    <circle cx="200" cy="200" r="9" fill="#0A0B0F"></circle>
    <polygon points="200,44 184,6 216,6" fill="#C9A961"></polygon>
  </svg>
  <div id="msg"></div>
</div>
<script>
var NOMBRES = __NOMBRES__;
var DESTINO = __DESTINO__;
var ANIMAR = __ANIMAR__;
var n = NOMBRES.length, cx = 200, cy = 200, R = 170, seg = 360 / n;
var NS = 'http://www.w3.org/2000/svg';
var g = document.getElementById('rueda');

function pt(a, r) {
  var t = a * Math.PI / 180;
  return [cx + r * Math.sin(t), cy - r * Math.cos(t)];
}
function el(tag, attrs) {
  var e = document.createElementNS(NS, tag);
  for (var k in attrs) e.setAttribute(k, attrs[k]);
  return e;
}

g.appendChild(el('circle', {cx: cx, cy: cy, r: R + 9, fill: '#0E1015',
  stroke: '#C9A961', 'stroke-width': 3}));

for (var i = 0; i < n; i++) {
  var a0 = i * seg, a1 = (i + 1) * seg;
  var fill = (i % 2 === 0) ? '#1A1D26' : '#11131A';
  if (n === 1) {
    g.appendChild(el('circle', {cx: cx, cy: cy, r: R, fill: fill,
      stroke: 'rgba(201,169,97,.45)', 'stroke-width': 1.2}));
  } else {
    var p0 = pt(a0, R), p1 = pt(a1, R);
    var d = 'M ' + cx + ' ' + cy + ' L ' + p0[0] + ' ' + p0[1] +
            ' A ' + R + ' ' + R + ' 0 ' + (seg > 180 ? 1 : 0) + ' 1 ' +
            p1[0] + ' ' + p1[1] + ' Z';
    g.appendChild(el('path', {d: d, fill: fill,
      stroke: 'rgba(201,169,97,.45)', 'stroke-width': 1.2}));
  }
  var mid = a0 + seg / 2;
  var nombre = String(NOMBRES[i]);
  if (nombre.length > 13) nombre = nombre.slice(0, 12) + '…';
  var fs = n <= 5 ? 17 : (n <= 8 ? 14 : 11);
  var tx = el('text', {x: cx + 34, y: cy + fs * 0.35, fill: '#ECE8DF',
    'font-size': fs, 'font-weight': 300, 'letter-spacing': '.04em',
    transform: 'rotate(' + (mid - 90) + ' ' + cx + ' ' + cy + ')'});
  tx.textContent = nombre;
  g.appendChild(tx);
}

g.style.transformOrigin = '200px 200px';

function mostrar() {
  var m = document.getElementById('msg');
  m.textContent = NOMBRES[DESTINO];
  m.style.opacity = 1;
}

if (DESTINO >= 0) {
  var centro = (DESTINO + 0.5) * seg;
  if (ANIMAR) {
    var final = 360 * 6 - centro + (Math.random() - 0.5) * seg * 0.6;
    g.style.transition = 'none';
    g.style.transform = 'rotate(0deg)';
    g.getBoundingClientRect();
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        g.style.transition = 'transform 4.6s cubic-bezier(.12,.6,.12,1)';
        g.style.transform = 'rotate(' + final + 'deg)';
      });
    });
    g.addEventListener('transitionend', mostrar);
  } else {
    g.style.transform = 'rotate(' + (-centro) + 'deg)';
    mostrar();
  }
}
</script>
"""


def ruleta_html(nombres, destino, animar):
    nj = json.dumps(nombres, ensure_ascii=False).replace("</", "<\\/")
    return (RULETA_HTML.replace("__NOMBRES__", nj)
            .replace("__DESTINO__", str(int(destino)))
            .replace("__ANIMAR__", "true" if animar else "false"))


# ---------- Utilidades de interfaz ----------
def money(x):
    return f"-${abs(x):,.2f}" if x < 0 else f"${x:,.2f}"


def encabezado(eyebrow, titulo):
    st.markdown(
        f'<div class="eyebrow">{eyebrow}</div>'
        f'<div class="title">{titulo}</div><div class="rule"></div>',
        unsafe_allow_html=True)


def seccion(texto):
    st.markdown(f'<div class="section">{texto}</div>', unsafe_allow_html=True)


def hero(etiqueta, monto):
    cls = "neg" if monto < 0 else ""
    st.markdown(
        f'<div class="hero"><div class="hero-label">{etiqueta}</div>'
        f'<div class="hero-amount {cls}">{money(monto)} '
        f'<span class="cur">{MONEDA}</span></div></div>',
        unsafe_allow_html=True)


def tarjetas(items):
    """items: lista de (etiqueta, titulo, monto)"""
    html = '<div class="grid">'
    for etiqueta, titulo, monto in items:
        cls = "neg" if monto < 0 else ""
        html += (f'<div class="card"><div class="card-type">{escape(str(etiqueta))}</div>'
                 f'<div class="card-name">{escape(str(titulo))}</div>'
                 f'<div class="card-amount {cls}">{money(monto)}</div></div>')
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)


def tarjetas_presupuesto(items):
    """items: lista de (nombre, tipo, asignado, gastado).
    tipo 'limite': gastar de más es malo. tipo 'meta': llegar al monto es bueno."""
    html = '<div class="grid">'
    for nombre, tipo, asig, gas in items:
        if asig > 0:
            pct = gas / asig * 100
        else:
            pct = 100.0 if gas > 0 else 0.0
        ancho = min(max(pct, 0.0), 100.0)
        if tipo == "meta":
            if asig > 0 and gas >= asig - 0.005:
                estado = "Cumplido"
            elif gas > 0:
                estado = "En proceso"
            else:
                estado = "Pendiente"
            valor = max(asig - gas, 0.0)
            etiqueta = "Falta"
            over = False
        else:
            if gas > asig + 0.005:
                estado = "Excedido"
                over = True
            elif pct >= 80:
                estado = "Casi al límite"
                over = False
            else:
                estado = "En orden"
                over = False
            valor = asig - gas
            etiqueta = "Queda"
        cls = "neg" if valor < 0 else ""
        clase_fill = "over" if over else ""
        html += (
            f'<div class="card"><div class="card-type">{estado}</div>'
            f'<div class="card-name">{escape(str(nombre))}</div>'
            f'<div class="clabel">{etiqueta}</div>'
            f'<div class="card-amount {cls}">{money(valor)}</div>'
            f'<div class="pbar"><div class="pfill {clase_fill}" '
            f'style="width:{ancho:.0f}%"></div></div>'
            f'<div class="pmeta"><span>Gastado {money(gas)}</span>'
            f'<span>de {money(asig)}</span></div></div>')
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)


def filas_presupuesto(items):
    """Versión compacta (una fila por apartado) para la pantalla."""
    html = '<div class="mini">'
    for nombre, tipo, asig, gas in items:
        if asig > 0:
            pct = gas / asig * 100
        else:
            pct = 100.0 if gas > 0 else 0.0
        ancho = min(max(pct, 0.0), 100.0)
        if tipo == "meta":
            cumplido = asig > 0 and gas >= asig - 0.005
            der = ("Cumplido" if cumplido
                   else f"Falta {money(max(asig - gas, 0.0))}")
            over = False
            neg = False
        else:
            resto = asig - gas
            der = f"Queda {money(resto)}"
            over = gas > asig + 0.005
            neg = resto < 0
        fill = "over" if over else ""
        cls = "neg" if neg else ""
        html += (
            f'<div class="mini-row"><span class="mini-name">'
            f'{escape(str(nombre))}</span>'
            f'<div class="pbar"><div class="pfill {fill}" '
            f'style="width:{ancho:.0f}%"></div></div>'
            f'<span class="mini-val {cls}">{der}</span></div>')
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)


def filas_simples(items):
    """items: lista de (nombre, texto, en_rojo)."""
    html = '<div class="mini">'
    for nombre, txt, neg in items:
        cls = "neg" if neg else ""
        html += (f'<div class="mini-row two"><span class="mini-name">'
                 f'{escape(str(nombre))}</span>'
                 f'<span class="mini-val {cls}">{escape(str(txt))}</span></div>')
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)


# ---------- Acceso ----------
def check_password():
    if st.session_state.get("ok"):
        return True
    _, centro, _ = st.columns([1, 1.2, 1])
    with centro:
        st.markdown(
            '<div style="height:18vh"></div>'
            '<div class="brand" style="text-align:center">PATRIMONIO</div>'
            '<div class="brand-sub" style="text-align:center">Private Ledger</div>',
            unsafe_allow_html=True)
        pwd = st.text_input("Acceso", type="password", label_visibility="collapsed",
                            placeholder="Contraseña")
        if pwd:
            if pwd == st.secrets["app_password"]:
                st.session_state["ok"] = True
                st.rerun()
            else:
                st.error("Contraseña incorrecta")
    return False


def es_pantalla():
    """True si la dirección trae ?pantalla=CLAVE y la clave es la correcta."""
    try:
        clave = str(st.secrets["screen_token"])
    except Exception:
        return False
    dado = str(st.query_params.get("pantalla", ""))
    if not clave or not dado:
        return False
    return hmac.compare_digest(dado.encode(), clave.encode())


MODO_PANTALLA = es_pantalla()
if not MODO_PANTALLA and not check_password():
    st.stop()


# ---------- Base de datos ----------
@st.cache_resource
def get_engine():
    return create_engine(st.secrets["db_url"], pool_pre_ping=True)


def run(sql, params=None):
    with get_engine().begin() as conn:
        conn.execute(text(sql), params or {})


def run_many(ops):
    """Ejecuta varias operaciones en una sola transacción."""
    with get_engine().begin() as conn:
        for sql, params in ops:
            conn.execute(text(sql), params)


def nn(x):
    """Convierte NaN/None de pandas en None, y lo demás en int."""
    return None if pd.isna(x) else int(x)


def txt_cat(x):
    """Texto de una categoría que puede venir vacía."""
    return str(x) if pd.notna(x) and x else "Sin categoría"


def registrar_abono(deuda_id, cuenta_id, fecha, monto, acreedor, desc=None):
    with get_engine().begin() as conn:
        mov_id = conn.execute(text("""
            INSERT INTO movimientos
                (cuenta_id, fecha, tipo, monto, categoria, descripcion)
            VALUES (:c, :f, 'gasto', :m, :cat, :d)
            RETURNING id"""),
            {"c": cuenta_id, "f": fecha, "m": monto,
             "cat": f"Deuda: {acreedor}",
             "d": desc or f"Abono a {acreedor}"}).scalar()
        conn.execute(text("UPDATE deudas SET saldo = saldo - :m WHERE id = :d"),
                     {"m": monto, "d": deuda_id})
        conn.execute(text("""
            INSERT INTO abonos_deuda (deuda_id, cuenta_id, fecha, monto, movimiento_id)
            VALUES (:d, :c, :f, :m, :mov)"""),
            {"d": deuda_id, "c": cuenta_id, "f": fecha, "m": monto, "mov": mov_id})


def _movimiento_de(conn, a):
    """Id del movimiento ligado al abono; en abonos antiguos busca uno igual."""
    if a["movimiento_id"] is not None:
        return a["movimiento_id"]
    if a["cuenta_id"] is None:
        return None
    r = conn.execute(text("""
        SELECT id FROM movimientos
        WHERE cuenta_id = :c AND fecha = :f AND monto = :m
          AND categoria IN ('Pago de deuda', :cat) AND descripcion = :d
        ORDER BY id DESC LIMIT 1"""),
        {"c": a["cuenta_id"], "f": a["fecha"], "m": a["monto"],
         "cat": f"Deuda: {a['acreedor']}",
         "d": f"Abono a {a['acreedor']}"}).fetchone()
    return r[0] if r else None


def editar_abono(a, monto, fecha, cuenta_id):
    with get_engine().begin() as conn:
        mov_id = _movimiento_de(conn, a)
        conn.execute(text("UPDATE deudas SET saldo = saldo + :v - :n WHERE id = :d"),
                     {"v": a["monto"], "n": monto, "d": a["deuda_id"]})
        if mov_id is None:
            mov_id = conn.execute(text("""
                INSERT INTO movimientos
                    (cuenta_id, fecha, tipo, monto, categoria, descripcion)
                VALUES (:c, :f, 'gasto', :m, :cat, :d)
                RETURNING id"""),
                {"c": cuenta_id, "f": fecha, "m": monto,
                 "cat": f"Deuda: {a['acreedor']}",
                 "d": f"Abono a {a['acreedor']}"}).scalar()
        else:
            conn.execute(text("""
                UPDATE movimientos SET cuenta_id = :c, fecha = :f, monto = :m
                WHERE id = :i"""),
                {"c": cuenta_id, "f": fecha, "m": monto, "i": mov_id})
        conn.execute(text("""
            UPDATE abonos_deuda
            SET cuenta_id = :c, fecha = :f, monto = :m, movimiento_id = :mov
            WHERE id = :i"""),
            {"c": cuenta_id, "f": fecha, "m": monto, "mov": mov_id, "i": a["id"]})


def eliminar_abono(a):
    with get_engine().begin() as conn:
        mov_id = _movimiento_de(conn, a)
        conn.execute(text("UPDATE deudas SET saldo = saldo + :m WHERE id = :d"),
                     {"m": a["monto"], "d": a["deuda_id"]})
        if mov_id is not None:
            conn.execute(text("DELETE FROM movimientos WHERE id = :i"), {"i": mov_id})
        conn.execute(text("DELETE FROM abonos_deuda WHERE id = :i"), {"i": a["id"]})


def query(sql, params=None):
    with get_engine().connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})


def init_db():
    run("""
        CREATE TABLE IF NOT EXISTS cuentas (
            id SERIAL PRIMARY KEY,
            nombre TEXT UNIQUE NOT NULL,
            tipo TEXT NOT NULL,
            saldo_inicial NUMERIC(12,2) NOT NULL DEFAULT 0
        )""")
    run("""
        CREATE TABLE IF NOT EXISTS movimientos (
            id SERIAL PRIMARY KEY,
            cuenta_id INT NOT NULL REFERENCES cuentas(id) ON DELETE CASCADE,
            fecha DATE NOT NULL,
            tipo TEXT NOT NULL,
            monto NUMERIC(12,2) NOT NULL,
            categoria TEXT,
            descripcion TEXT
        )""")
    run("""
        CREATE TABLE IF NOT EXISTS deudas (
            id SERIAL PRIMARY KEY,
            acreedor TEXT UNIQUE NOT NULL,
            saldo NUMERIC(12,2) NOT NULL DEFAULT 0,
            pago_fijo NUMERIC(12,2) NOT NULL DEFAULT 0
        )""")
    run("""
        CREATE TABLE IF NOT EXISTS abonos_deuda (
            id SERIAL PRIMARY KEY,
            deuda_id INT NOT NULL REFERENCES deudas(id) ON DELETE CASCADE,
            cuenta_id INT REFERENCES cuentas(id) ON DELETE SET NULL,
            fecha DATE NOT NULL,
            monto NUMERIC(12,2) NOT NULL
        )""")
    run("""ALTER TABLE abonos_deuda
           ADD COLUMN IF NOT EXISTS movimiento_id INT
           REFERENCES movimientos(id) ON DELETE SET NULL""")
    run("""
        CREATE TABLE IF NOT EXISTS presupuesto_partidas (
            id SERIAL PRIMARY KEY,
            tipo TEXT NOT NULL,
            nombre TEXT NOT NULL,
            valor NUMERIC(12,2) NOT NULL DEFAULT 0
        )""")
    run("""
        CREATE TABLE IF NOT EXISTS presupuestos (
            id SERIAL PRIMARY KEY,
            fecha_inicio DATE NOT NULL,
            fecha_fin DATE NOT NULL,
            periodo TEXT NOT NULL,
            monto NUMERIC(12,2) NOT NULL,
            creado TIMESTAMP NOT NULL DEFAULT NOW()
        )""")
    run("""
        CREATE TABLE IF NOT EXISTS presupuesto_lineas (
            id SERIAL PRIMARY KEY,
            presupuesto_id INT NOT NULL REFERENCES presupuestos(id) ON DELETE CASCADE,
            categoria TEXT NOT NULL,
            tipo TEXT NOT NULL,
            asignado NUMERIC(12,2) NOT NULL
        )""")
    run("""ALTER TABLE presupuestos
           ADD COLUMN IF NOT EXISTS estado TEXT NOT NULL DEFAULT 'activo'""")
    run("ALTER TABLE presupuestos ADD COLUMN IF NOT EXISTS cerrado_en DATE")
    # Solo puede haber un presupuesto activo: los anteriores pasan al historial
    run("""
        UPDATE presupuestos SET estado = 'cerrado', cerrado_en = fecha_fin
        WHERE estado = 'activo'
          AND id < (SELECT COALESCE(MAX(id), 0) FROM presupuestos
                    WHERE estado = 'activo')""")
    run("""
        CREATE TABLE IF NOT EXISTS ruleta_giros (
            id SERIAL PRIMARY KEY,
            creado TIMESTAMP NOT NULL DEFAULT NOW(),
            deuda_id INT NOT NULL REFERENCES deudas(id) ON DELETE CASCADE,
            monto NUMERIC(12,2) NOT NULL,
            giros INT NOT NULL DEFAULT 1,
            estado TEXT NOT NULL DEFAULT 'pendiente'
        )""")


def saldos():
    df = query("""
        SELECT c.id, c.nombre, c.tipo,
               c.saldo_inicial + COALESCE(SUM(
                   CASE WHEN m.tipo = 'ingreso' THEN m.monto
                        WHEN m.tipo = 'gasto' THEN -m.monto END), 0) AS saldo
        FROM cuentas c
        LEFT JOIN movimientos m ON m.cuenta_id = c.id
        GROUP BY c.id
        ORDER BY c.nombre
    """)
    df["saldo"] = df["saldo"].astype(float)
    return df


def cargar_plan():
    """Porcentajes del reparto automático y qué hacer con el sobrante."""
    df = query("SELECT nombre, valor FROM presupuesto_partidas WHERE tipo = 'plan'")
    guardado = {r.nombre: float(r.valor) for r in df.itertuples()}
    plan = [(n, guardado.get(n, p)) for n, p in PLAN_BASE]
    extra_a_deudas = guardado.get("_extra", 1.0) >= 0.5
    return plan, extra_a_deudas


def guardar_plan(plan, extra_a_deudas):
    ops = [("DELETE FROM presupuesto_partidas WHERE tipo = 'plan'", {})]
    for n, v in plan:
        ops.append(("""INSERT INTO presupuesto_partidas (tipo, nombre, valor)
                       VALUES ('plan', :n, :v)""", {"n": n, "v": float(v)}))
    ops.append(("""INSERT INTO presupuesto_partidas (tipo, nombre, valor)
                   VALUES ('plan', '_extra', :v)""",
                {"v": 1.0 if extra_a_deudas else 0.0}))
    run_many(ops)


def guardar_presupuesto(inicio, fin, periodo, monto, lineas):
    """lineas: lista de (categoria, tipo, asignado)."""
    with get_engine().begin() as conn:
        # Si un presupuesto cerrado se empalma con el nuevo, su cierre se recorre
        conn.execute(text("""
            UPDATE presupuestos
            SET fecha_fin = GREATEST(fecha_inicio, CAST(:i AS date) - 1)
            WHERE estado = 'cerrado' AND fecha_fin >= :i"""), {"i": inicio})
        pid = conn.execute(text("""
            INSERT INTO presupuestos (fecha_inicio, fecha_fin, periodo, monto)
            VALUES (:i, :f, :p, :m) RETURNING id"""),
            {"i": inicio, "f": fin, "p": periodo, "m": float(monto)}).scalar()
        for cat, tipo, asig in lineas:
            conn.execute(text("""
                INSERT INTO presupuesto_lineas (presupuesto_id, categoria, tipo, asignado)
                VALUES (:p, :c, :t, :a)"""),
                {"p": pid, "c": cat, "t": tipo, "a": float(asig)})


def cerrar_presupuesto(pid, hoy):
    run("""
        UPDATE presupuestos
        SET estado = 'cerrado', cerrado_en = :h,
            fecha_fin = GREATEST(fecha_inicio, LEAST(fecha_fin, :h))
        WHERE id = :i""", {"h": hoy, "i": int(pid)})


def reabrir_presupuesto(pid):
    run("""UPDATE presupuestos SET estado = 'activo', cerrado_en = NULL
           WHERE id = :i""", {"i": int(pid)})


def eliminar_presupuesto(pid):
    run("DELETE FROM presupuestos WHERE id = :i", {"i": int(pid)})


def editar_fechas(pid, inicio, fin, periodo):
    run("""UPDATE presupuestos
           SET fecha_inicio = :i, fecha_fin = :f, periodo = :p
           WHERE id = :id""",
        {"i": inicio, "f": fin, "p": periodo, "id": int(pid)})


def _recalcular_monto(conn, pid):
    """El monto del presupuesto es la suma de sus apartados."""
    conn.execute(text("""
        UPDATE presupuestos
        SET monto = COALESCE((SELECT SUM(asignado) FROM presupuesto_lineas
                              WHERE presupuesto_id = :p), 0)
        WHERE id = :p"""), {"p": int(pid)})


def ajustar_linea(pid, linea_id, nuevo):
    with get_engine().begin() as conn:
        conn.execute(text("""
            UPDATE presupuesto_lineas SET asignado = :a
            WHERE id = :i AND presupuesto_id = :p"""),
            {"a": float(nuevo), "i": int(linea_id), "p": int(pid)})
        _recalcular_monto(conn, pid)


def mover_entre_lineas(origen_id, destino_id, monto):
    run_many([
        ("UPDATE presupuesto_lineas SET asignado = asignado - :m WHERE id = :i",
         {"m": float(monto), "i": int(origen_id)}),
        ("UPDATE presupuesto_lineas SET asignado = asignado + :m WHERE id = :i",
         {"m": float(monto), "i": int(destino_id)}),
    ])


def agregar_linea(pid, categoria, tipo, asignado):
    with get_engine().begin() as conn:
        conn.execute(text("""
            INSERT INTO presupuesto_lineas (presupuesto_id, categoria, tipo, asignado)
            VALUES (:p, :c, :t, :a)"""),
            {"p": int(pid), "c": categoria, "t": tipo, "a": float(asignado)})
        _recalcular_monto(conn, pid)


def quitar_linea(pid, linea_id):
    with get_engine().begin() as conn:
        conn.execute(text("""
            DELETE FROM presupuesto_lineas
            WHERE id = :i AND presupuesto_id = :p"""),
            {"i": int(linea_id), "p": int(pid)})
        _recalcular_monto(conn, pid)


def lineas_de(pid):
    lin = query("""SELECT id, categoria, tipo, asignado FROM presupuesto_lineas
                   WHERE presupuesto_id = :p ORDER BY id""", {"p": int(pid)})
    lin["asignado"] = lin["asignado"].astype(float)
    return lin


def presupuesto_activo():
    """El presupuesto activo y sus líneas (o None, None)."""
    p = query("""SELECT id, fecha_inicio, fecha_fin, periodo, monto
                 FROM presupuestos WHERE estado = 'activo'
                 ORDER BY id DESC LIMIT 1""")
    if p.empty:
        return None, None
    r = p.iloc[0]
    act = {
        "id": int(r["id"]),
        "inicio": pd.to_datetime(r["fecha_inicio"]).date(),
        "fin": pd.to_datetime(r["fecha_fin"]).date(),
        "periodo": r["periodo"],
        "monto": float(r["monto"]),
    }
    return act, lineas_de(act["id"])


def ruleta_pendiente():
    """El resultado de la ruleta que aún no se paga (o None)."""
    p = query("""
        SELECT r.id, r.deuda_id, r.monto, r.giros, d.acreedor, d.saldo
        FROM ruleta_giros r JOIN deudas d ON d.id = r.deuda_id
        WHERE r.estado = 'pendiente'
        ORDER BY r.id DESC LIMIT 1""")
    if p.empty:
        return None
    r = p.iloc[0]
    return {
        "id": int(r["id"]),
        "deuda_id": int(r["deuda_id"]),
        "monto": float(r["monto"]),
        "giros": int(r["giros"]),
        "acreedor": r["acreedor"],
        "saldo": float(r["saldo"]),
    }


def guardar_giro(deuda_id, monto, giros):
    with get_engine().begin() as conn:
        conn.execute(text("""UPDATE ruleta_giros SET estado = 'cancelado'
                             WHERE estado = 'pendiente'"""))
        conn.execute(text("""
            INSERT INTO ruleta_giros (deuda_id, monto, giros)
            VALUES (:d, :m, :g)"""),
            {"d": int(deuda_id), "m": float(monto), "g": int(giros)})


def cerrar_giro(rid, estado):
    run("UPDATE ruleta_giros SET estado = :e WHERE id = :i",
        {"e": estado, "i": int(rid)})


def datos_presupuesto(ini, fin, lin):
    """Calcula lo gastado por apartado. Devuelve (items, otros, ingresos)."""
    gas = query("""
        SELECT COALESCE(categoria, 'Sin categoría') AS categoria,
               SUM(monto) AS total
        FROM movimientos
        WHERE tipo = 'gasto' AND fecha BETWEEN :i AND :f
        GROUP BY 1""", {"i": ini, "f": fin})
    gasto_cat = {r.categoria: float(r.total) for r in gas.itertuples()}

    abd = query("""
        SELECT d.acreedor, SUM(a.monto) AS total
        FROM abonos_deuda a JOIN deudas d ON d.id = a.deuda_id
        WHERE a.fecha BETWEEN :i AND :f
        GROUP BY d.acreedor""", {"i": ini, "f": fin})
    gasto_deuda = {f"Deuda: {r.acreedor}": float(r.total) for r in abd.itertuples()}

    ing = query("""
        SELECT COALESCE(categoria, 'Sin categoría') AS categoria,
               SUM(monto) AS total
        FROM movimientos
        WHERE tipo = 'ingreso' AND COALESCE(categoria, '') <> 'Transferencia'
          AND fecha BETWEEN :i AND :f
        GROUP BY 1 ORDER BY 2 DESC""", {"i": ini, "f": fin})
    ingresos = {r.categoria: float(r.total) for r in ing.itertuples()}

    items = []
    for r in lin.itertuples():
        if r.categoria.startswith("Deuda: "):
            g = gasto_deuda.get(r.categoria, 0.0)
        else:
            g = gasto_cat.get(r.categoria, 0.0)
        items.append((r.categoria, r.tipo, float(r.asignado), g))

    otros = sum(
        v for k, v in gasto_cat.items()
        if k not in BUCKETS and k not in ("Transferencia", "Pago de deuda")
        and not k.startswith("Deuda: "))
    return items, otros, ingresos


def mostrar_resumen(ini, fin, lin, etiqueta_hero, historial=False):
    """Seguimiento (presupuesto activo) o resumen final (historial)."""
    items, otros, ingresos = datos_presupuesto(ini, fin, lin)

    asig_total = sum(i[2] for i in items)
    gast_total = sum(i[3] for i in items)
    ing_total = sum(ingresos.values())

    hero(etiqueta_hero, asig_total - gast_total)

    seccion("Resumen")
    tarjetas([
        ("Presupuestado", "Total asignado", asig_total),
        ("Ejecutado", "Gastado en categorías", gast_total),
        ("Aparte", "Gastos fuera del presupuesto", otros),
        ("Entró", "Ingresos registrados", ing_total),
    ])

    seccion("Categorías")
    tarjetas_presupuesto(items)

    excedidas = [(n, g - a) for n, t, a, g in items
                 if t == "limite" and g > a + 0.005]
    if excedidas:
        st.warning("Te pasaste en: " + ", ".join(
            f"{n} (+{money(x)})" for n, x in excedidas) + ".")

    if not historial:
        return

    # ----- Extras del resumen final -----
    limites = [(n, a, g) for n, t, a, g in items if t == "limite"]
    metas = [(n, a, g) for n, t, a, g in items if t == "meta" and a > 0]
    resp = sum(1 for _, a, g in limites if g <= a + 0.005)
    cump = sum(1 for _, a, g in metas if g >= a - 0.005)
    st.caption(f"Límites respetados: {resp} de {len(limites)} · "
               f"Metas cumplidas: {cump} de {len(metas)}")

    if items:
        seccion("Asignado contra gastado")
        dfc = pd.DataFrame(
            [{"categoria": n, "asignado": a, "gastado": g}
             for n, _, a, g in items])
        eje = alt.Axis(format="$,.0f", labelColor="#8B8A86",
                       gridColor="#1D2029", domain=False)
        base = alt.Chart(dfc).encode(
            y=alt.Y("categoria:N", sort=None, title=None,
                    axis=alt.Axis(labelColor="#ECE8DF", domain=False,
                                  ticks=False)))
        capa_asig = base.mark_bar(color="#2A2D37", size=20).encode(
            x=alt.X("asignado:Q", title=None, axis=eje),
            tooltip=["categoria",
                     alt.Tooltip("asignado:Q", format="$,.2f")])
        capa_gast = base.mark_bar(color="#C9A961", size=8).encode(
            x=alt.X("gastado:Q", title=None, axis=eje),
            tooltip=["categoria",
                     alt.Tooltip("gastado:Q", format="$,.2f")])
        chart = (alt.layer(capa_asig, capa_gast)
                 .properties(height=46 * len(dfc) + 20)
                 .configure_view(strokeWidth=0)
                 .configure(background="transparent"))
        st.altair_chart(chart, use_container_width=True)
        st.caption("Barra gruesa: lo asignado. Barra dorada: lo gastado.")

    if ingresos:
        seccion("Ingresos del periodo")
        tarjetas([("Ingreso", c, v) for c, v in ingresos.items()])


def editor_presupuesto(pid, lin, ini, fin, periodo, pref):
    """Edita fechas, periodo y apartados de un presupuesto (activo o cerrado).
    pref evita claves repetidas cuando hay varios editores en pantalla."""
    que = st.selectbox(
        "Qué quieres editar",
        ["Fechas y periodo",
         "Mover dinero entre apartados",
         "Cambiar el monto de un apartado",
         "Agregar una deuda",
         "Quitar un apartado"], key=f"{pref}_que")
    opts_l = {f"{r.categoria} — asignado {money(r.asignado)}": r
              for r in lin.itertuples()}
    claves_l = list(opts_l)

    # ----- Fechas y periodo -----
    if que == "Fechas y periodo":
        periodos = ["Catorcenal", "Mensual"]
        if periodo not in periodos:
            periodos = [periodo] + periodos
        with st.form(f"{pref}_fechas_{pid}"):
            n_ini = st.date_input("Inicio", value=ini, key=f"{pref}_ini_{pid}")
            n_fin = st.date_input("Fin", value=fin, key=f"{pref}_fin_{pid}")
            n_per = st.selectbox("Periodo", periodos,
                                 index=periodos.index(periodo),
                                 key=f"{pref}_per_{pid}")
            if st.form_submit_button("Guardar fechas"):
                if n_fin < n_ini:
                    st.error("La fecha final no puede ser antes de la inicial.")
                else:
                    editar_fechas(pid, n_ini, n_fin, n_per)
                    st.toast("Fechas actualizadas")
                    st.rerun()
        st.caption("Los gastos y abonos se cuentan entre estas fechas.")

    # ----- Mover dinero entre apartados -----
    elif que == "Mover dinero entre apartados":
        if len(claves_l) < 2:
            st.caption("Necesitas al menos dos apartados.")
        else:
            with st.form(f"{pref}_mover_{pid}"):
                l_o = st.selectbox("Sacar de", claves_l, key=f"{pref}_o_{pid}")
                l_d = st.selectbox("Mandar a", claves_l, index=1,
                                   key=f"{pref}_d_{pid}")
                m_mov = st.number_input("Monto", min_value=0.0, step=10.0,
                                        format="%.2f", key=f"{pref}_m_{pid}")
                if st.form_submit_button("Mover"):
                    o, dd_ = opts_l[l_o], opts_l[l_d]
                    if o.id == dd_.id:
                        st.error("Elige apartados distintos.")
                    elif m_mov <= 0:
                        st.error("El monto debe ser mayor a 0.")
                    elif m_mov > o.asignado + 0.001:
                        st.error(f"{o.categoria} solo tiene "
                                 f"{money(o.asignado)} asignado.")
                    else:
                        mover_entre_lineas(int(o.id), int(dd_.id), m_mov)
                        st.toast("Dinero movido")
                        st.rerun()

    # ----- Cambiar el monto de un apartado -----
    elif que == "Cambiar el monto de un apartado":
        if not claves_l:
            st.caption("Este presupuesto no tiene apartados.")
        else:
            csel_l = st.selectbox("Apartado", claves_l, key=f"{pref}_lin_{pid}")
            l_sel = opts_l[csel_l]
            with st.form(f"{pref}_monto_{pid}_{l_sel.id}"):
                nuevo = st.number_input(
                    "Nuevo monto asignado", min_value=0.0,
                    value=float(l_sel.asignado), step=10.0, format="%.2f",
                    key=f"{pref}_nuevo_{pid}_{l_sel.id}")
                if st.form_submit_button("Guardar monto"):
                    ajustar_linea(pid, int(l_sel.id), nuevo)
                    st.toast("Apartado actualizado")
                    st.rerun()

    # ----- Agregar una deuda -----
    elif que == "Agregar una deuda":
        deu_aj = query("""SELECT id, acreedor, saldo, pago_fijo
                          FROM deudas WHERE saldo > 0 ORDER BY acreedor""")
        deu_aj["saldo"] = deu_aj["saldo"].astype(float)
        deu_aj["pago_fijo"] = deu_aj["pago_fijo"].astype(float)
        existentes = set(lin["categoria"])
        libres = [r for r in deu_aj.itertuples()
                  if f"Deuda: {r.acreedor}" not in existentes]
        if not libres:
            st.caption("Todas tus deudas con saldo ya están en este "
                       "presupuesto.")
        else:
            opts_dd = {f"{r.acreedor} — debes {money(r.saldo)}": r
                       for r in libres}
            dsel_aj = st.selectbox("Deuda", list(opts_dd),
                                   key=f"{pref}_deuda_{pid}")
            dd = opts_dd[dsel_aj]
            with st.form(f"{pref}_add_{pid}_{dd.id}"):
                monto_dd = st.number_input(
                    "Monto para este presupuesto", min_value=0.0,
                    value=float(min(dd.pago_fijo, dd.saldo)), step=10.0,
                    format="%.2f", key=f"{pref}_montodd_{pid}_{dd.id}")
                if st.form_submit_button("Agregar"):
                    if monto_dd <= 0:
                        st.error("El monto debe ser mayor a 0.")
                    else:
                        agregar_linea(pid, f"Deuda: {dd.acreedor}", "meta",
                                      monto_dd)
                        st.toast("Deuda agregada al presupuesto")
                        st.rerun()

    # ----- Quitar un apartado -----
    else:
        if not claves_l:
            st.caption("Este presupuesto no tiene apartados.")
        else:
            q_sel = st.selectbox("Apartado", claves_l, key=f"{pref}_q_{pid}")
            q = opts_l[q_sel]
            ok_q = st.checkbox("Confirmo que quiero quitar este apartado",
                               key=f"{pref}_qc_{pid}_{q.id}")
            if st.button("Quitar apartado", key=f"{pref}_qb_{pid}"):
                if ok_q:
                    quitar_linea(pid, int(q.id))
                    st.toast("Apartado quitado")
                    st.rerun()
                else:
                    st.warning("Marca la casilla para confirmar.")


# ---------- Pantalla siempre encendida (solo lectura) ----------
def _zona_mx():
    try:
        return ZoneInfo("America/Mexico_City")
    except Exception:
        return timezone(timedelta(hours=-6))


@st.fragment(run_every="180s")
def _pantalla_datos():
    ahora = datetime.now(_zona_mx())
    hoy = ahora.date()
    inicio_mes = hoy.replace(day=1)

    # De noche baja el brillo; el contenido se mueve unos pixeles cada rato
    noche = ahora.hour >= 23 or ahora.hour < 6
    brillo = "0.4" if noche else "1"
    dx = (ahora.minute % 5 - 2) * 3
    dy = ((ahora.minute // 5) % 5 - 2) * 3
    st.markdown(
        f"<style>.stApp{{filter:brightness({brillo});}}"
        f".block-container{{transform:translate({dx}px,{dy}px);}}</style>",
        unsafe_allow_html=True)

    cuentas = saldos()
    total = float(cuentas["saldo"].sum()) if not cuentas.empty else 0.0
    act, lin = presupuesto_activo()

    # Flujo del mes (ingresos y gastos, sin transferencias)
    flujo = query("""
        SELECT tipo, SUM(monto) AS total FROM movimientos
        WHERE COALESCE(categoria, '') <> 'Transferencia'
          AND fecha BETWEEN :i AND :f
        GROUP BY tipo""", {"i": inicio_mes, "f": hoy})
    ing_mes = float(flujo.loc[flujo["tipo"] == "ingreso", "total"].sum())
    gas_mes = float(flujo.loc[flujo["tipo"] == "gasto", "total"].sum())

    # En qué se va el dinero: top 5 categorías, sin deudas ni transferencias
    catdf = query("""
        SELECT COALESCE(categoria, 'Sin categoría') AS categoria,
               SUM(monto) AS total
        FROM movimientos
        WHERE tipo = 'gasto' AND fecha BETWEEN :i AND :f
        GROUP BY 1 ORDER BY 2 DESC""", {"i": inicio_mes, "f": hoy})
    top = [(r.categoria, float(r.total)) for r in catdf.itertuples()
           if r.categoria not in ("Transferencia", "Pago de deuda")
           and not r.categoria.startswith("Deuda: ")][:5]

    # --- Reloj y total ---
    fecha_txt = f"{DIAS[ahora.weekday()]}, {ahora.day} de {MESES[ahora.month - 1]}"
    reloj = (RELOJ_HTML.replace("__HORA__", ahora.strftime("%H:%M"))
             .replace("__FECHA__", fecha_txt))
    arriba_izq, arriba_der = st.columns([1, 1.3])
    with arriba_izq:
        components.html(reloj, height=150)
    with arriba_der:
        hero("Total disponible", total)

    # --- Cuentas, mes y presupuesto ---
    izq, der = st.columns(2)
    with izq:
        seccion("Cuentas")
        if cuentas.empty:
            st.caption("Sin cuentas.")
        else:
            tarjetas([(r["tipo"], r["nombre"], r["saldo"])
                      for _, r in cuentas.iterrows()])

        seccion("Este mes")
        tarjetas([("Mes en curso", "Ingresos", ing_mes),
                  ("Mes en curso", "Gastos", gas_mes),
                  ("Mes en curso", "Flujo neto", ing_mes - gas_mes)])

        if top:
            seccion("En qué se va")
            filas_simples([(n, money(v), False) for n, v in top])

    with der:
        seccion("Presupuesto")
        if act is None:
            st.caption("Sin presupuesto activo.")
        else:
            items, _, _ = datos_presupuesto(act["inicio"], act["fin"], lin)
            visibles = [i for i in items if not i[0].startswith("Deuda: ")]
            queda = sum(a - g for _, t, a, g in visibles if t == "limite")
            dias = (act["fin"] - hoy).days + 1
            if dias > 1:
                texto_dias = f"{dias} días restantes"
            elif dias == 1:
                texto_dias = "último día"
            else:
                texto_dias = "periodo terminado"
            st.markdown(
                f'<div class="mini-head">Te queda <b>{money(queda)}</b> '
                f'para gastar · {texto_dias}</div>', unsafe_allow_html=True)
            filas_presupuesto(visibles)


def pantalla():
    st.markdown(CSS_PANTALLA, unsafe_allow_html=True)
    components.html(RELOAD_HTML, height=0)
    _pantalla_datos()


try:
    init_db()
except Exception as e:
    st.error(f"Error de conexión: {e}")
    st.stop()

if MODO_PANTALLA:
    pantalla()
    st.stop()

# ---------- Navegación ----------
st.sidebar.markdown(
    '<div class="brand">PATRIMONIO</div><div class="brand-sub">Private Ledger</div>',
    unsafe_allow_html=True)
pagina = st.sidebar.radio(
    "Menú",
    ["Resumen", "Registrar", "Movimientos", "Cuentas", "Presupuesto", "Ruleta",
     "Deudas"],
    label_visibility="collapsed")

# Conserva lo capturado en Presupuesto al cambiar de sección
for _k in ("pp_monto", "pp_per", "pp_usar", "pp_inicio"):
    if _k in st.session_state:
        st.session_state[_k] = st.session_state[_k]

# ---------- Resumen ----------
if pagina == "Resumen":
    encabezado("Visión general", "Patrimonio líquido")
    df = saldos()
    if df.empty:
        st.info("Aún no tienes cuentas. Crea la primera en la sección **Cuentas**.")
    else:
        hero("Total disponible", df["saldo"].sum())

        seccion("Por categoría de activo")
        por_tipo = df.groupby("tipo")["saldo"].sum()
        tarjetas([("Activo", t, v) for t, v in por_tipo.items()])

        seccion("Posiciones")
        tarjetas([(r["tipo"], r["nombre"], r["saldo"]) for _, r in df.iterrows()])

        seccion("Flujo del mes")
        flujo = query("""
            SELECT tipo, SUM(monto) AS total FROM movimientos
            WHERE COALESCE(categoria, '') <> 'Transferencia'
              AND date_trunc('month', fecha) = date_trunc('month', CURRENT_DATE)
            GROUP BY tipo
        """)
        ing = float(flujo.loc[flujo["tipo"] == "ingreso", "total"].sum())
        gas = float(flujo.loc[flujo["tipo"] == "gasto", "total"].sum())
        tarjetas([("Mes en curso", "Ingresos", ing),
                  ("Mes en curso", "Gastos", gas),
                  ("Mes en curso", "Flujo neto", ing - gas)])

        seccion("Gasto del mes por categoría")
        g = query("""
            SELECT COALESCE(categoria, 'Sin categoría') AS categoria,
                   SUM(monto) AS total
            FROM movimientos
            WHERE tipo = 'gasto'
              AND COALESCE(categoria, '') <> 'Transferencia'
              AND date_trunc('month', fecha) = date_trunc('month', CURRENT_DATE)
            GROUP BY 1 ORDER BY 2 DESC
        """)
        if g.empty:
            st.caption("Sin gastos registrados este mes.")
        else:
            g["total"] = g["total"].astype(float)
            chart = (
                alt.Chart(g)
                .mark_bar(color="#C9A961", size=14)
                .encode(
                    x=alt.X("total:Q", title=None,
                            axis=alt.Axis(format="$,.0f", labelColor="#8B8A86",
                                          gridColor="#1D2029", domain=False)),
                    y=alt.Y("categoria:N", sort="-x", title=None,
                            axis=alt.Axis(labelColor="#ECE8DF", domain=False,
                                          ticks=False)),
                    tooltip=["categoria", alt.Tooltip("total:Q", format="$,.2f")],
                )
                .properties(height=40 * len(g) + 20)
                .configure_view(strokeWidth=0)
                .configure(background="transparent")
            )
            st.altair_chart(chart, use_container_width=True)

# ---------- Registrar ----------
elif pagina == "Registrar":
    encabezado("Operaciones", "Registrar movimiento")
    cuentas = saldos()
    deu_reg = query("""SELECT id, acreedor, saldo FROM deudas
                       WHERE saldo > 0 ORDER BY acreedor""")
    deu_reg["saldo"] = deu_reg["saldo"].astype(float)
    deuda_por_cat = {f"Deuda: {r.acreedor}": r for r in deu_reg.itertuples()}
    cats_gasto = BUCKETS + list(deuda_por_cat) + CATEGORIAS

    if cuentas.empty:
        st.info("Primero crea una cuenta en la sección **Cuentas**.")
    else:
        nombres = dict(zip(cuentas["nombre"], cuentas["id"]))
        tab1, tab2 = st.tabs(["Gasto / Ingreso", "Transferencia"])

        with tab1:
            # El tipo va fuera del formulario para que cambie la lista de categorías
            tipo = st.radio("Tipo", ["Gasto", "Ingreso"], horizontal=True,
                            key="reg_tipo")
            with st.form("mov", clear_on_submit=True):
                cuenta = st.selectbox("Cuenta", list(nombres))
                monto = st.number_input("Monto", min_value=0.0, step=10.0, format="%.2f")
                if tipo == "Gasto":
                    categoria = st.selectbox("Categoría", cats_gasto,
                                             key="reg_cat_gasto")
                    st.caption("Las categorías «Deuda: ...» bajan el saldo de esa "
                               "deuda automáticamente, como un abono.")
                else:
                    categoria = st.selectbox("Categoría", CATEGORIAS_INGRESO,
                                             key="reg_cat_ingreso")
                desc = st.text_input("Descripción (opcional)")
                fecha = st.date_input("Fecha", value=date.today())
                if st.form_submit_button("Guardar"):
                    if monto <= 0:
                        st.error("El monto debe ser mayor a 0.")
                    elif tipo == "Gasto" and categoria in deuda_por_cat:
                        d = deuda_por_cat[categoria]
                        if monto > d.saldo + 0.001:
                            st.error(f"El monto supera lo que debes "
                                     f"({money(d.saldo)}).")
                        else:
                            registrar_abono(int(d.id), int(nombres[cuenta]), fecha,
                                            float(monto), d.acreedor,
                                            desc.strip() or None)
                            st.success("Abono registrado; el saldo de la deuda "
                                       "se actualizó")
                    else:
                        run("""INSERT INTO movimientos
                               (cuenta_id, fecha, tipo, monto, categoria, descripcion)
                               VALUES (:c, :f, :t, :m, :cat, :d)""",
                            {"c": int(nombres[cuenta]), "f": fecha,
                             "t": tipo.lower(), "m": monto,
                             "cat": categoria, "d": desc})
                        st.success("Movimiento guardado")

        with tab2:
            with st.form("transf", clear_on_submit=True):
                origen = st.selectbox("Desde", list(nombres), key="o")
                destino = st.selectbox("Hacia", list(nombres), key="d")
                monto_t = st.number_input("Monto", min_value=0.0, step=10.0,
                                          format="%.2f", key="mt")
                fecha_t = st.date_input("Fecha", value=date.today(), key="ft")
                if st.form_submit_button("Transferir"):
                    if origen == destino:
                        st.error("Elige cuentas distintas.")
                    elif monto_t <= 0:
                        st.error("El monto debe ser mayor a 0.")
                    else:
                        base = {"f": fecha_t, "m": monto_t, "cat": "Transferencia"}
                        run("""INSERT INTO movimientos
                               (cuenta_id, fecha, tipo, monto, categoria, descripcion)
                               VALUES (:c, :f, 'gasto', :m, :cat, :d)""",
                            {**base, "c": int(nombres[origen]), "d": f"A {destino}"})
                        run("""INSERT INTO movimientos
                               (cuenta_id, fecha, tipo, monto, categoria, descripcion)
                               VALUES (:c, :f, 'ingreso', :m, :cat, :d)""",
                            {**base, "c": int(nombres[destino]), "d": f"De {origen}"})
                        st.success("Transferencia registrada")

# ---------- Movimientos ----------
elif pagina == "Movimientos":
    encabezado("Historial", "Libro de movimientos")
    cuentas = saldos()
    filtro = st.selectbox("Cuenta", ["Todas"] + list(cuentas["nombre"]))

    sql = """
        SELECT m.id, m.fecha, c.nombre AS cuenta, m.tipo, m.monto,
               m.categoria, m.descripcion
        FROM movimientos m JOIN cuentas c ON c.id = m.cuenta_id
    """
    params = {}
    if filtro != "Todas":
        sql += " WHERE c.nombre = :n"
        params["n"] = filtro
    sql += " ORDER BY m.fecha DESC, m.id DESC LIMIT 200"

    mov = query(sql, params)
    if mov.empty:
        st.caption("Sin movimientos.")
    else:
        mov["monto"] = mov["monto"].astype(float)
        mov["fecha"] = pd.to_datetime(mov["fecha"])
        st.dataframe(
            mov, hide_index=True, use_container_width=True,
            column_config={
                "monto": st.column_config.NumberColumn("Monto", format="$%.2f"),
                "fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
            })

        # ----- Cambiar la categoría de un movimiento -----
        seccion("Cambiar la categoría de un movimiento")
        opts_m = {
            f"#{r.id} · {r.fecha.strftime('%d/%m/%Y')} · {r.cuenta} · "
            f"{money(r.monto)} · {txt_cat(r.categoria)}": r
            for r in mov.itertuples()
        }
        msel = st.selectbox("Movimiento", list(opts_m), key="rc_mov")
        m_sel = opts_m[msel]
        cat_actual = txt_cat(m_sel.categoria)
        if (cat_actual.startswith("Deuda: ")
                or cat_actual in ("Pago de deuda", "Transferencia")):
            st.caption("Este movimiento es un pago de deuda o una transferencia. "
                       "Si está mal, corrígelo en Deudas (Editar abono) o "
                       "elimínalo y regístralo otra vez.")
        else:
            base_cats = (BUCKETS + CATEGORIAS if m_sel.tipo == "gasto"
                         else CATEGORIAS_INGRESO)
            opciones_cat = (base_cats if cat_actual in base_cats
                            else [cat_actual] + base_cats)
            nueva_cat = st.selectbox(
                "Nueva categoría", opciones_cat,
                index=opciones_cat.index(cat_actual), key=f"rc_cat_{m_sel.id}")
            if st.button("Guardar categoría"):
                if nueva_cat == cat_actual:
                    st.info("Ya está en esa categoría.")
                else:
                    run("UPDATE movimientos SET categoria = :c WHERE id = :i",
                        {"c": nueva_cat, "i": int(m_sel.id)})
                    st.toast("Categoría actualizada")
                    st.rerun()

        seccion("Eliminar un movimiento")
        id_borrar = st.number_input("ID del movimiento", min_value=0, step=1)
        if st.button("Eliminar"):
            ab_m = query("""
                SELECT a.id, a.deuda_id, a.cuenta_id, a.movimiento_id,
                       a.fecha, a.monto, d.acreedor
                FROM abonos_deuda a JOIN deudas d ON d.id = a.deuda_id
                WHERE a.movimiento_id = :i""", {"i": int(id_borrar)})
            if not ab_m.empty:
                r = ab_m.iloc[0]
                eliminar_abono({
                    "id": int(r["id"]),
                    "deuda_id": int(r["deuda_id"]),
                    "cuenta_id": nn(r["cuenta_id"]),
                    "movimiento_id": int(r["movimiento_id"]),
                    "fecha": r["fecha"],
                    "monto": float(r["monto"]),
                    "acreedor": r["acreedor"],
                })
                st.toast("Eliminado; el saldo de la deuda se restauró")
            else:
                run("DELETE FROM movimientos WHERE id = :i", {"i": int(id_borrar)})
                st.toast("Eliminado (si el ID existía)")
            st.rerun()

# ---------- Cuentas ----------
elif pagina == "Cuentas":
    encabezado("Portafolio", "Cuentas")
    df = saldos()
    if not df.empty:
        tarjetas([(r["tipo"], r["nombre"], r["saldo"]) for _, r in df.iterrows()])

    seccion("Nueva cuenta")
    with st.form("cuenta", clear_on_submit=True):
        nombre = st.text_input("Nombre (ej. BBVA débito, Cartera)")
        tipo = st.selectbox("Tipo", TIPOS_CUENTA)
        saldo = st.number_input("Saldo actual de hoy", step=100.0, format="%.2f")
        if st.form_submit_button("Crear cuenta"):
            if not nombre.strip():
                st.error("Pon un nombre.")
            else:
                try:
                    run("""INSERT INTO cuentas (nombre, tipo, saldo_inicial)
                           VALUES (:n, :t, :s)""",
                        {"n": nombre.strip(), "t": tipo, "s": saldo})
                    st.success("Cuenta creada")
                    st.rerun()
                except Exception:
                    st.error("Ya existe una cuenta con ese nombre.")

# ---------- Presupuesto ----------
elif pagina == "Presupuesto":
    encabezado("Planeación", "Presupuesto")
    hoy = date.today()
    act, lin = presupuesto_activo()
    plan, extra_a_deudas = cargar_plan()

    tab_act, tab_hist = st.tabs(["Presupuesto activo", "Historial"])

    # =================== PRESUPUESTO ACTIVO ===================
    with tab_act:
        if act is not None:
            # ----- Seguimiento -----
            ini, fin = act["inicio"], act["fin"]
            seccion(f"Activo · {ini.strftime('%d/%m/%Y')} al "
                    f"{fin.strftime('%d/%m/%Y')}")
            mostrar_resumen(ini, fin, lin, "Te queda del presupuesto")

            if hoy > fin:
                st.info("Este presupuesto ya terminó. Ciérralo para crear el "
                        "siguiente.")

            # ----- Editar -----
            seccion("Editar presupuesto")
            with st.expander("Fechas, apartados y montos"):
                editor_presupuesto(act["id"], lin, ini, fin, act["periodo"],
                                   "act")

            # ----- Cerrar -----
            seccion("Cerrar presupuesto")
            st.caption("Al cerrarlo pasa al historial con su resumen final y "
                       "ya puedes crear uno nuevo.")
            confirma = st.checkbox("Confirmo que quiero cerrar este presupuesto",
                                   key=f"cerrar_{act['id']}")
            if st.button("Cerrar presupuesto"):
                if confirma:
                    cerrar_presupuesto(act["id"], hoy)
                    st.toast("Presupuesto cerrado; quedó en el historial")
                    st.rerun()
                else:
                    st.warning("Marca la casilla para confirmar.")

            # ----- Eliminar -----
            seccion("Eliminar presupuesto")
            st.caption("Se borra por completo, sin pasar al historial. Tus "
                       "gastos e ingresos no cambian.")
            conf_del = st.checkbox("Confirmo que quiero eliminar este "
                                   "presupuesto", key=f"deladj_{act['id']}")
            if st.button("Eliminar presupuesto activo"):
                if conf_del:
                    eliminar_presupuesto(act["id"])
                    st.toast("Presupuesto eliminado")
                    st.rerun()
                else:
                    st.warning("Marca la casilla para confirmar.")
        else:
            # ----- Crear un presupuesto nuevo -----
            cuentas = saldos()
            total_cuentas = (float(cuentas["saldo"].sum())
                             if not cuentas.empty else 0.0)
            deu = query("""SELECT id, acreedor, saldo, pago_fijo FROM deudas
                           WHERE saldo > 0 ORDER BY saldo ASC, id ASC""")
            deu["saldo"] = deu["saldo"].astype(float)
            deu["pago_fijo"] = deu["pago_fijo"].astype(float)

            st.caption("No tienes un presupuesto activo. Calcula uno y actívalo.")
            c1, c2 = st.columns([1.3, 1])
            monto = c1.number_input("¿Cuánto recibes?", min_value=0.0,
                                    step=100.0, format="%.2f", key="pp_monto")
            periodo = c2.radio("Periodo", ["Catorcenal", "Mensual"],
                               horizontal=True, key="pp_per")
            n_cat = 1 if periodo == "Catorcenal" else 2
            usar = st.checkbox(
                f"Sumar lo que ya tengo en cuentas ({money(total_cuentas)})",
                value=False, key="pp_usar")
            disponible = monto + (max(total_cuentas, 0.0) if usar else 0.0)

            if disponible <= 0:
                st.info("Escribe cuánto recibes y la página hace el reparto "
                        "por ti.")
            else:
                # --- Cálculo automático ---
                categorias = [(n, disponible * p / 100) for n, p in plan]
                bolsa = max(disponible - sum(m for _, m in categorias), 0.0)

                necesidad = {r.acreedor: min(r.pago_fijo * n_cat, r.saldo)
                             for r in deu.itertuples()}
                pagos = {}
                restante = bolsa
                for r in deu.itertuples():      # primero las deudas más chicas
                    pago = min(necesidad[r.acreedor], restante)
                    pagos[r.acreedor] = pago
                    restante -= pago
                falta = sum(necesidad.values()) - sum(pagos.values())

                if extra_a_deudas and restante > 0:
                    for r in deu.itertuples():
                        adelanto = min(r.saldo - pagos[r.acreedor], restante)
                        pagos[r.acreedor] += adelanto
                        restante -= adelanto
                ahorro_extra = max(restante, 0.0)

                # Líneas que se guardarían como presupuesto activo
                lineas = []
                for n, m in categorias:
                    if n == "Ahorro":
                        m += ahorro_extra
                    lineas.append((n, "meta" if n in META else "limite",
                                   round(m, 2)))
                for r in deu.itertuples():
                    if pagos[r.acreedor] > 0.01:
                        lineas.append((f"Deuda: {r.acreedor}", "meta",
                                       round(pagos[r.acreedor], 2)))

                # --- Vista previa ---
                hero("A repartir", disponible)

                seccion("Tu reparto")
                tarjetas([("Destino", n, m) for n, t, m in lineas
                          if not n.startswith("Deuda: ")])

                if deu.empty:
                    st.caption("No tienes deudas con saldo, así que esa parte "
                               "se fue a ahorro.")
                else:
                    seccion("Deudas")

                    def estado(p, need, saldo):
                        if p >= saldo - 0.01:
                            return "Se liquida"
                        if p < 0.01 and need >= 0.01:
                            return "Sin fondos"
                        if p < need - 0.01:
                            return "Pago parcial"
                        if p > need + 0.01:
                            return "Pago + adelanto"
                        return "Pago completo"

                    tarjetas([
                        (estado(pagos[r.acreedor], necesidad[r.acreedor],
                                r.saldo), r.acreedor, pagos[r.acreedor])
                        for r in deu.itertuples()
                    ])
                    if falta > 0.01:
                        st.warning(
                            f"Con este monto no alcanzan los pagos fijos de "
                            f"tus deudas: faltan {money(falta)}. Se pagaron "
                            f"primero las más chicas.")
                    if ahorro_extra > 0.01:
                        st.caption(f"Sobraron {money(ahorro_extra)} y se "
                                   f"sumaron a tu ahorro.")
                    if n_cat == 2:
                        st.caption("En modo mensual se cuentan 2 catorcenas de "
                                   "pagos fijos.")

                # --- Activar ---
                seccion("Activar")
                inicio = st.date_input("Inicio del periodo", value=hoy,
                                       key="pp_inicio")
                if n_cat == 1:
                    fin_p = inicio + timedelta(days=13)
                else:
                    fin_p = (pd.Timestamp(inicio) + pd.DateOffset(months=1)
                             - pd.Timedelta(days=1)).date()
                st.caption(f"Los gastos se cuentan del "
                           f"{inicio.strftime('%d/%m/%Y')} al "
                           f"{fin_p.strftime('%d/%m/%Y')}.")
                if st.button("Activar este presupuesto"):
                    guardar_presupuesto(inicio, fin_p, periodo, disponible,
                                        lineas)
                    st.toast("Presupuesto activado")
                    st.rerun()

        # --- Ajustes opcionales del reparto automático ---
        with st.expander("Ajustar reparto automático (opcional)"):
            st.caption("Por defecto la página usa estos porcentajes al calcular "
                       "un presupuesto nuevo. Lo que no asignes aquí se "
                       "destina a tus deudas.")
            nuevos = []
            cols = st.columns(len(plan))
            for col, (n, p) in zip(cols, plan):
                v = col.number_input(f"{n} (%)", min_value=0.0,
                                     max_value=100.0, value=float(p), step=1.0,
                                     key=f"plan_{n}")
                nuevos.append((n, v))
            suma = sum(v for _, v in nuevos)
            st.caption(f"Deudas recibe el {100 - suma:.0f}% restante.")
            opcion_extra = st.radio(
                "Si sobra dinero después de los pagos fijos de tus deudas",
                ["Adelantar a la deuda más chica", "Mandarlo a ahorro"],
                index=0 if extra_a_deudas else 1, key="plan_extra")
            if st.button("Guardar ajustes"):
                if suma > 100:
                    st.error("Los porcentajes no pueden pasar de 100%.")
                else:
                    guardar_plan(nuevos, opcion_extra.startswith("Adelantar"))
                    st.toast("Ajustes guardados")
                    st.rerun()

    # =================== HISTORIAL ===================
    with tab_hist:
        hist = query("""
            SELECT id, fecha_inicio, fecha_fin, periodo, monto, cerrado_en
            FROM presupuestos WHERE estado = 'cerrado'
            ORDER BY id DESC""")
        if hist.empty:
            st.info("Aún no has cerrado ningún presupuesto. Cuando cierres uno, "
                    "aparecerá aquí con su resumen.")
        else:
            opciones = {}
            for r in hist.itertuples():
                i_ = pd.to_datetime(r.fecha_inicio).date()
                f_ = pd.to_datetime(r.fecha_fin).date()
                etiqueta = (f"{i_.strftime('%d/%m/%Y')} → "
                            f"{f_.strftime('%d/%m/%Y')} · {r.periodo} · "
                            f"{money(float(r.monto))}")
                opciones[etiqueta] = (int(r.id), i_, f_, r.periodo)
            sel = st.selectbox("Presupuesto", list(opciones), key="hist_sel")
            pid, h_ini, h_fin, h_per = opciones[sel]
            lineas_h = lineas_de(pid)

            seccion(f"Resumen final · {h_ini.strftime('%d/%m/%Y')} al "
                    f"{h_fin.strftime('%d/%m/%Y')}")
            mostrar_resumen(h_ini, h_fin, lineas_h, "Quedó sin gastar",
                            historial=True)

            # ----- Editar -----
            seccion("Editar presupuesto")
            with st.expander("Fechas, apartados y montos"):
                editor_presupuesto(pid, lineas_h, h_ini, h_fin, h_per,
                                   f"h{pid}")

            # ----- Reabrir -----
            if act is None:
                seccion("Reabrir")
                st.caption("Si lo cerraste por error, puedes volver a dejarlo "
                           "como presupuesto activo.")
                if st.button("Reabrir este presupuesto"):
                    reabrir_presupuesto(pid)
                    st.toast("Presupuesto reabierto")
                    st.rerun()

            # ----- Eliminar -----
            seccion("Eliminar del historial")
            conf_h = st.checkbox("Confirmo que quiero eliminar este presupuesto "
                                 "del historial", key=f"delh_{pid}")
            if st.button("Eliminar presupuesto"):
                if conf_h:
                    eliminar_presupuesto(pid)
                    st.toast("Presupuesto eliminado del historial")
                    st.rerun()
                else:
                    st.warning("Marca la casilla para confirmar.")

# ---------- Ruleta ----------
elif pagina == "Ruleta":
    encabezado("Pagos", "Ruleta de deudas")
    hoy_r = datetime.now(_zona_mx()).date()

    if st.session_state.pop("rul_festejo", False):
        st.balloons()
        st.success("Abono registrado; el saldo de la deuda bajó.")

    deu_r = query("""SELECT id, acreedor, saldo, pago_fijo FROM deudas
                     WHERE saldo > 0 ORDER BY acreedor""")
    deu_r["saldo"] = deu_r["saldo"].astype(float)
    cuentas_r = saldos()
    total_r = float(cuentas_r["saldo"].sum()) if not cuentas_r.empty else 0.0

    # Lo que aún te queda por gastar en el presupuesto (sin deudas) se aparta
    act_r, lin_r = presupuesto_activo()
    apartado = 0.0
    nota = ""
    if act_r is None:
        nota = ("No tienes presupuesto activo, así que se usa todo tu "
                "disponible.")
    elif hoy_r > act_r["fin"]:
        nota = ("Tu presupuesto ya terminó, así que no se aparta nada de él. "
                "Ciérralo y crea el siguiente.")
    else:
        items_r, _, _ = datos_presupuesto(act_r["inicio"], act_r["fin"], lin_r)
        apartado = sum(max(a - g, 0.0) for n, t, a, g in items_r
                       if not n.startswith("Deuda: "))
    libre = max(total_r - apartado, 0.0)

    pend = ruleta_pendiente()
    if pend is not None and pend["saldo"] <= 0.005:
        cerrar_giro(pend["id"], "cancelado")
        pend = None

    if deu_r.empty:
        st.info("No tienes deudas con saldo, así que no hay nada que girar.")
    else:
        animar = bool(st.session_state.pop("rul_animar", False))
        nombres = list(deu_r["acreedor"])
        destino = (nombres.index(pend["acreedor"])
                   if pend is not None and pend["acreedor"] in nombres else -1)

        def hacer_giro(giros):
            i = random.SystemRandom().randrange(len(deu_r))
            d = deu_r.iloc[i]
            monto_g = math.floor(min(libre, float(d["saldo"])) * 100) / 100
            guardar_giro(int(d["id"]), monto_g, giros)
            st.session_state["rul_animar"] = True
            st.rerun()

        col_rueda, col_info = st.columns([1.1, 1])
        with col_rueda:
            components.html(
                ruleta_html(nombres, destino, animar and destino >= 0),
                height=430)

        with col_info:
            tarjetas([
                ("Disponible", "En tus cuentas", total_r),
                ("Apartado", "Por gastar en el presupuesto", apartado),
                ("Libre", "Para abonar a deudas", libre),
            ])
            if nota:
                st.caption(nota)

            if pend is None:
                st.caption("Gira la ruleta: te toca una deuda al azar y el "
                           "monto es todo lo que te sobra, hasta el saldo de "
                           "esa deuda.")
                if libre < 0.01:
                    st.warning("Ahora mismo no te sobra dinero para deudas: "
                               "todo tu disponible está apartado.")
                elif st.button("Girar la ruleta"):
                    hacer_giro(1)
            else:
                if animar and destino >= 0:
                    # El resultado aparece cuando la rueda ya frenó
                    st.markdown(
                        "<style>@media (prefers-reduced-motion: no-preference)"
                        "{.st-key-rul_res{opacity:0;"
                        "animation:rulAparece .8s ease 4.9s forwards;}"
                        "@keyframes rulAparece{to{opacity:1;}}}</style>",
                        unsafe_allow_html=True)

                with st.container(key="rul_res"):
                    pago = min(pend["monto"], pend["saldo"])
                    seccion("Te tocó")
                    tarjetas([("Abona", pend["acreedor"], pago)])
                    st.caption(f"Debes {money(pend['saldo'])} y te toca "
                               f"abonar {money(pago)}.")

                    opts_cr = {f"{r.nombre} — disponible {money(r.saldo)}": r
                               for r in cuentas_r.itertuples()}
                    if not opts_cr:
                        st.info("Necesitas una cuenta para pagar.")
                    else:
                        with st.form("rul_pagar"):
                            csel = st.selectbox("Pagar desde", list(opts_cr))
                            if st.form_submit_button("Pagar ahora"):
                                c = opts_cr[csel]
                                if pago <= 0:
                                    st.error("No hay nada que abonar.")
                                elif c.saldo + 0.001 < pago:
                                    st.error(f"Esa cuenta solo tiene "
                                             f"{money(c.saldo)}. Elige otra o "
                                             f"pasa dinero desde Registrar → "
                                             f"Transferencia.")
                                else:
                                    registrar_abono(
                                        int(pend["deuda_id"]), int(c.id),
                                        hoy_r, float(pago), pend["acreedor"],
                                        "Abono por ruleta")
                                    cerrar_giro(pend["id"], "pagado")
                                    st.session_state["rul_festejo"] = True
                                    st.rerun()

                    if pend["giros"] < 2:
                        if libre < 0.01:
                            st.caption("No hay dinero libre para volver a "
                                       "girar.")
                        else:
                            st.caption("Puedes girar una vez más. Después "
                                       "tendrás que pagar el resultado.")
                            if st.button("Girar otra vez"):
                                hacer_giro(2)
                    else:
                        st.caption("Ya usaste tu giro extra: toca pagar este "
                                   "abono.")

# ---------- Deudas ----------
elif pagina == "Deudas":
    encabezado("Pasivos", "Deudas")
    deu = query("SELECT id, acreedor, saldo, pago_fijo FROM deudas ORDER BY saldo DESC")
    deu["saldo"] = deu["saldo"].astype(float)
    deu["pago_fijo"] = deu["pago_fijo"].astype(float)

    cuentas = saldos()
    opts_c = {f"{r.nombre} — disponible {money(r.saldo)}": r
              for r in cuentas.itertuples()}

    ab = query("""
        SELECT a.id, a.deuda_id, a.cuenta_id, a.movimiento_id, a.fecha, a.monto,
               d.acreedor, c.nombre AS cuenta
        FROM abonos_deuda a
        JOIN deudas d ON d.id = a.deuda_id
        LEFT JOIN cuentas c ON c.id = a.cuenta_id
        ORDER BY a.fecha DESC, a.id DESC LIMIT 50
    """)
    ab["monto"] = ab["monto"].astype(float)

    if not deu.empty:
        st.markdown(
            f'<div class="hero"><div class="hero-label">Total adeudado</div>'
            f'<div class="hero-amount neg">{money(deu["saldo"].sum())} '
            f'<span class="cur">{MONEDA}</span></div></div>',
            unsafe_allow_html=True)

        seccion("Por acreedor")
        tarjetas([(f"Abono {money(r.pago_fijo)}", r.acreedor, -r.saldo)
                  for r in deu.itertuples()])

        seccion("Compromiso por periodo")
        tarjetas([("Suma de pagos fijos", "Total por periodo",
                   float(deu["pago_fijo"].sum()))])

    seccion("Gestión")
    tab1, tab2, tab3, tab4 = st.tabs(
        ["Abonar", "Nueva", "Editar deuda", "Editar abono"])

    # --- Abonar ---
    with tab1:
        if deu.empty or cuentas.empty:
            st.info("Necesitas al menos una deuda y una cuenta.")
        else:
            opts_d = {f"{r.acreedor} — debes {money(r.saldo)}": r
                      for r in deu.itertuples()}
            dsel = st.selectbox("Deuda", list(opts_d), key="ab_deuda")
            d = opts_d[dsel]
            with st.form(f"abono_{d.id}", clear_on_submit=True):
                csel = st.selectbox("Pagar desde", list(opts_c))
                monto = st.number_input(
                    "Monto del abono", min_value=0.0,
                    value=min(d.pago_fijo, d.saldo), step=10.0, format="%.2f")
                fecha = st.date_input("Fecha", value=date.today())
                if st.form_submit_button("Registrar abono"):
                    c = opts_c[csel]
                    if monto <= 0:
                        st.error("El monto debe ser mayor a 0.")
                    elif monto > d.saldo:
                        st.error("El abono supera el saldo de la deuda.")
                    else:
                        registrar_abono(int(d.id), int(c.id), fecha, monto, d.acreedor)
                        st.toast("Abono registrado")
                        st.rerun()

    # --- Nueva ---
    with tab2:
        with st.form("deuda_nueva", clear_on_submit=True):
            acreedor = st.text_input("Acreedor (a quién le debes)")
            saldo_n = st.number_input("Saldo actual", min_value=0.0, step=100.0,
                                      format="%.2f")
            pago_n = st.number_input("Pago fijo por periodo", min_value=0.0,
                                     step=10.0, format="%.2f")
            if st.form_submit_button("Agregar deuda"):
                if not acreedor.strip():
                    st.error("Pon el nombre del acreedor.")
                else:
                    try:
                        run("""INSERT INTO deudas (acreedor, saldo, pago_fijo)
                               VALUES (:a, :s, :p)""",
                            {"a": acreedor.strip(), "s": saldo_n, "p": pago_n})
                        st.toast("Deuda agregada")
                        st.rerun()
                    except Exception:
                        st.error("Ya existe una deuda con ese acreedor.")

    # --- Editar deuda ---
    with tab3:
        if deu.empty:
            st.info("Aún no hay deudas para editar.")
        else:
            opts_e = {r.acreedor: r for r in deu.itertuples()}
            esel = st.selectbox("Deuda", list(opts_e), key="ed_deuda")
            e = opts_e[esel]
            with st.form(f"edit_{e.id}"):
                saldo_e = st.number_input("Saldo actual", min_value=0.0,
                                          value=float(e.saldo), step=100.0,
                                          format="%.2f")
                pago_e = st.number_input("Pago fijo por periodo", min_value=0.0,
                                         value=float(e.pago_fijo), step=10.0,
                                         format="%.2f")
                if st.form_submit_button("Guardar cambios"):
                    run("UPDATE deudas SET saldo = :s, pago_fijo = :p WHERE id = :i",
                        {"s": saldo_e, "p": pago_e, "i": int(e.id)})
                    st.toast("Deuda actualizada")
                    st.rerun()

            confirmar = st.checkbox("Confirmo que quiero eliminar esta deuda",
                                    key=f"conf_{e.id}")
            if st.button("Eliminar deuda") and confirmar:
                run("DELETE FROM deudas WHERE id = :i", {"i": int(e.id)})
                st.toast("Deuda eliminada")
                st.rerun()

    # --- Editar abono ---
    with tab4:
        if ab.empty or cuentas.empty:
            st.info("Aún no hay abonos para editar.")
        else:
            opts_a = {
                f"#{r.id} · {pd.to_datetime(r.fecha).strftime('%d/%m/%Y')} · "
                f"{r.acreedor} · {money(r.monto)}": r
                for r in ab.itertuples()
            }
            asel = st.selectbox("Abono", list(opts_a), key="ed_abono")
            r = opts_a[asel]
            a = {
                "id": int(r.id),
                "deuda_id": int(r.deuda_id),
                "cuenta_id": nn(r.cuenta_id),
                "movimiento_id": nn(r.movimiento_id),
                "fecha": pd.to_datetime(r.fecha).date(),
                "monto": float(r.monto),
                "acreedor": r.acreedor,
            }
            saldo_deuda = float(deu.loc[deu["id"] == a["deuda_id"], "saldo"].iloc[0])
            limite = saldo_deuda + a["monto"]

            claves = list(opts_c)
            idx = next((i for i, k in enumerate(claves)
                        if int(opts_c[k].id) == a["cuenta_id"]), 0)

            st.caption(f"Deuda: {a['acreedor']} · el abono puede llegar hasta "
                       f"{money(limite)}")
            with st.form(f"edab_{a['id']}"):
                csel = st.selectbox("Cuenta de pago", claves, index=idx)
                monto_a = st.number_input("Monto del abono", min_value=0.0,
                                          value=a["monto"], step=10.0, format="%.2f")
                fecha_a = st.date_input("Fecha", value=a["fecha"])
                if st.form_submit_button("Guardar cambios"):
                    if monto_a <= 0:
                        st.error("El monto debe ser mayor a 0.")
                    elif monto_a > limite + 0.001:
                        st.error("El abono supera lo que debes de esa deuda.")
                    else:
                        editar_abono(a, monto_a, fecha_a, int(opts_c[csel].id))
                        st.toast("Abono actualizado")
                        st.rerun()

            confirmar_a = st.checkbox(
                "Confirmo que quiero eliminar este abono (el saldo de la deuda "
                "vuelve a subir y se borra el gasto)", key=f"confab_{a['id']}")
            if st.button("Eliminar abono") and confirmar_a:
                eliminar_abono(a)
                st.toast("Abono eliminado")
                st.rerun()

    # --- Historial ---
    if not ab.empty:
        seccion("Últimos abonos")
        h = ab[["id", "fecha", "acreedor", "cuenta", "monto"]].copy()
        h["fecha"] = pd.to_datetime(h["fecha"])
        st.dataframe(
            h, hide_index=True, use_container_width=True,
            column_config={
                "monto": st.column_config.NumberColumn("Monto", format="$%.2f"),
                "fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
            })
