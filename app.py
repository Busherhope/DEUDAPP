import streamlit as st
import pandas as pd
import altair as alt
from html import escape
from datetime import date
from sqlalchemy import create_engine, text

st.set_page_config(page_title="Patrimonio", page_icon="◆", layout="wide")

MONEDA = "MXN"
CATEGORIAS = ["Comida", "Transporte", "Servicios", "Salud", "Escuela",
              "Ocio", "Ropa", "Hogar", "Otros"]
TIPOS_CUENTA = ["Débito", "Efectivo", "Otro"]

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


if not check_password():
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


def registrar_abono(deuda_id, cuenta_id, fecha, monto, acreedor):
    with get_engine().begin() as conn:
        mov_id = conn.execute(text("""
            INSERT INTO movimientos
                (cuenta_id, fecha, tipo, monto, categoria, descripcion)
            VALUES (:c, :f, 'gasto', :m, 'Pago de deuda', :d)
            RETURNING id"""),
            {"c": cuenta_id, "f": fecha, "m": monto,
             "d": f"Abono a {acreedor}"}).scalar()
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
          AND categoria = 'Pago de deuda' AND descripcion = :d
        ORDER BY id DESC LIMIT 1"""),
        {"c": a["cuenta_id"], "f": a["fecha"], "m": a["monto"],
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
                VALUES (:c, :f, 'gasto', :m, 'Pago de deuda', :d)
                RETURNING id"""),
                {"c": cuenta_id, "f": fecha, "m": monto,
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


def cargar_partidas(tipo):
    df = query("""SELECT nombre, valor FROM presupuesto_partidas
                  WHERE tipo = :t ORDER BY id""", {"t": tipo})
    df["valor"] = df["valor"].astype(float)
    return df


def limpiar_partidas(df):
    """Lista de (nombre, valor) sin filas vacías."""
    filas = []
    for r in df.itertuples():
        nombre = r.nombre
        if nombre is None or pd.isna(nombre) or not str(nombre).strip():
            continue
        valor = 0.0 if pd.isna(r.valor) else float(r.valor)
        filas.append((str(nombre).strip(), valor))
    return filas


def guardar_partidas(tipo, df):
    ops = [("DELETE FROM presupuesto_partidas WHERE tipo = :t", {"t": tipo})]
    for nombre, valor in limpiar_partidas(df):
        ops.append(("""INSERT INTO presupuesto_partidas (tipo, nombre, valor)
                       VALUES (:t, :n, :v)""",
                    {"t": tipo, "n": nombre, "v": valor}))
    run_many(ops)


try:
    init_db()
except Exception as e:
    st.error(f"Error de conexión: {e}")
    st.stop()

# ---------- Navegación ----------
st.sidebar.markdown(
    '<div class="brand">PATRIMONIO</div><div class="brand-sub">Private Ledger</div>',
    unsafe_allow_html=True)
pagina = st.sidebar.radio(
    "Menú",
    ["Resumen", "Registrar", "Movimientos", "Cuentas", "Presupuesto", "Deudas"],
    label_visibility="collapsed")

# Conserva lo capturado en Presupuesto al cambiar de sección
for _k in ("pp_n", "pp_ing1", "pp_ing2", "pp_usar", "pp_reserva"):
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
    if cuentas.empty:
        st.info("Primero crea una cuenta en la sección **Cuentas**.")
    else:
        nombres = dict(zip(cuentas["nombre"], cuentas["id"]))
        tab1, tab2 = st.tabs(["Gasto / Ingreso", "Transferencia"])

        with tab1:
            with st.form("mov", clear_on_submit=True):
                cuenta = st.selectbox("Cuenta", list(nombres))
                tipo = st.radio("Tipo", ["Gasto", "Ingreso"], horizontal=True)
                monto = st.number_input("Monto", min_value=0.0, step=10.0, format="%.2f")
                categoria = st.selectbox("Categoría", CATEGORIAS)
                desc = st.text_input("Descripción (opcional)")
                fecha = st.date_input("Fecha", value=date.today())
                if st.form_submit_button("Guardar"):
                    if monto <= 0:
                        st.error("El monto debe ser mayor a 0.")
                    else:
                        run("""INSERT INTO movimientos
                               (cuenta_id, fecha, tipo, monto, categoria, descripcion)
                               VALUES (:c, :f, :t, :m, :cat, :d)""",
                            {"c": int(nombres[cuenta]), "f": fecha,
                             "t": tipo.lower(), "m": monto,
                             "cat": categoria if tipo == "Gasto" else "Ingreso",
                             "d": desc})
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

        seccion("Eliminar un movimiento")
        id_borrar = st.number_input("ID del movimiento", min_value=0, step=1)
        if st.button("Eliminar"):
            run("DELETE FROM movimientos WHERE id = :i", {"i": int(id_borrar)})
            st.success("Eliminado (si el ID existía).")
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

    cuentas = saldos()
    total_cuentas = float(cuentas["saldo"].sum()) if not cuentas.empty else 0.0
    deu = query("""SELECT id, acreedor, saldo, pago_fijo FROM deudas
                   WHERE saldo > 0 ORDER BY saldo DESC""")
    deu["saldo"] = deu["saldo"].astype(float)
    deu["pago_fijo"] = deu["pago_fijo"].astype(float)

    # El resultado se pinta arriba, pero se calcula con lo que se captura abajo
    resumen = st.container()

    # --- 1. Periodo e ingresos ---
    seccion("1 · Periodo e ingresos")
    n_cat = st.radio(
        "Qué quieres presupuestar", [1, 2], index=1, horizontal=True, key="pp_n",
        format_func=lambda n: "Solo esta catorcena" if n == 1
        else "Mes completo (2 catorcenas)")
    c1, c2 = st.columns(2)
    ing1 = c1.number_input("Ingreso de esta catorcena", min_value=0.0,
                           step=100.0, format="%.2f", key="pp_ing1")
    ing2 = 0.0
    if n_cat == 2:
        ing2 = c2.number_input("Ingreso estimado de la siguiente catorcena",
                               min_value=0.0, step=100.0, format="%.2f",
                               key="pp_ing2")
    ingreso = ing1 + ing2

    # --- 2. Lo que ya tengo ---
    seccion("2 · Lo que ya tengo")
    usar = st.checkbox(
        f"Incluir mi dinero disponible en cuentas ({money(total_cuentas)})",
        value=True, key="pp_usar")
    reserva = 0.0
    if usar:
        reserva = st.number_input("Reserva que no quiero tocar", min_value=0.0,
                                  step=100.0, format="%.2f", key="pp_reserva")
    usable = max(0.0, total_cuentas - reserva) if usar else 0.0

    # --- 3. Pagos de deudas ---
    seccion("3 · Pagos de deudas")
    pago_deudas = 0.0
    if deu.empty:
        st.caption("No tienes deudas con saldo pendiente.")
    else:
        pagos = {
            f"{r.acreedor} — {money(min(r.pago_fijo * n_cat, r.saldo))}":
                min(r.pago_fijo * n_cat, r.saldo)
            for r in deu.itertuples()
        }
        elegidas = st.multiselect(
            "Deudas que vas a pagar en este periodo", list(pagos),
            default=list(pagos))
        pago_deudas = float(sum(pagos[k] for k in elegidas))
        st.caption("Se usa el pago fijo de cada deuda por catorcena, sin pasar de "
                   "lo que debes. Quita las que ya pagaste o no pagarás.")

    # --- 4. Gastos fijos ---
    seccion("4 · Gastos fijos por catorcena")
    fijos_df = st.data_editor(
        cargar_partidas("fijo"), num_rows="dynamic", hide_index=True,
        use_container_width=True, key="pp_fijos",
        column_config={
            "nombre": st.column_config.TextColumn("Concepto"),
            "valor": st.column_config.NumberColumn(
                "Monto por catorcena", format="$%.2f", min_value=0.0),
        })
    gastos_fijos = sum(v for _, v in limpiar_partidas(fijos_df)) * n_cat
    if st.button("Guardar gastos fijos"):
        guardar_partidas("fijo", fijos_df)
        st.session_state.pop("pp_fijos", None)
        st.toast("Gastos fijos guardados")
        st.rerun()

    # --- 5. Reparto del sobrante ---
    seccion("5 · Reparto del sobrante (%)")
    var_df = st.data_editor(
        cargar_partidas("variable"), num_rows="dynamic", hide_index=True,
        use_container_width=True, key="pp_var",
        column_config={
            "nombre": st.column_config.TextColumn("Categoría"),
            "valor": st.column_config.NumberColumn(
                "% del sobrante", format="%.1f", min_value=0.0, max_value=100.0),
        })
    variables = limpiar_partidas(var_df)
    st.caption("Los cambios en las tablas ya se usan en el cálculo; pulsa Guardar "
               "para conservarlos la próxima vez.")
    if st.button("Guardar reparto"):
        guardar_partidas("variable", var_df)
        st.session_state.pop("pp_var", None)
        st.toast("Reparto guardado")
        st.rerun()

    # --- Resultado ---
    disponible = ingreso + usable
    comprometido = pago_deudas + gastos_fijos
    libre = disponible - comprometido

    with resumen:
        hero("Libre para repartir", libre)
        if libre < 0:
            st.warning(
                f"Te faltan {money(-libre)}. Puedes bajar gastos fijos, quitar "
                "alguna deuda de este periodo o usar parte de tu reserva.")

        seccion("Desglose")
        tarjetas([
            ("Entra", "Ingreso del periodo", ingreso),
            ("Ya tengo", "Dinero usable en cuentas", usable),
            ("Sale", "Pagos de deudas", -pago_deudas),
            ("Sale", "Gastos fijos", -gastos_fijos),
        ])

        if libre > 0 and variables:
            seccion("Reparto sugerido del sobrante")
            total_pct = sum(v for _, v in variables)
            items = [("Sugerido", n, libre * v / 100) for n, v in variables]
            if total_pct < 100:
                items.append(("Sin asignar", f"{100 - total_pct:.0f}% restante",
                              libre * (100 - total_pct) / 100))
            tarjetas(items)
            if total_pct > 100:
                st.warning(f"Tus porcentajes suman {total_pct:.0f}%. "
                           "Ajústalos para que no pasen de 100%.")
        elif libre > 0:
            st.caption("Define abajo tus categorías con porcentaje para ver "
                       "cómo repartir lo que sobra.")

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
