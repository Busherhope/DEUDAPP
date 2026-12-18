import streamlit as st
import pandas as pd
import altair as alt
from html import escape
from datetime import date, timedelta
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
            f'