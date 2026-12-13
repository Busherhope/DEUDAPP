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
    "Menú", ["Resumen", "Registrar", "Movimientos", "Cuentas", "Deudas"],
    label_visibility="collapsed")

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

# ---------- Deudas ----------
elif pagina == "Deudas":
    encabezado("Pasivos", "Deudas")
    deu = query("SELECT id, acreedor, saldo, pago_fijo FROM deudas ORDER BY saldo DESC")
    deu["saldo"] = deu["saldo"].astype(float)
    deu["pago_fijo"] = deu["pago_fijo"].astype(float)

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
    tab1, tab2, tab3 = st.tabs(["Abonar", "Nueva", "Editar"])

    # --- Abonar ---
    with tab1:
        cuentas = saldos()
        if deu.empty or cuentas.empty:
            st.info("Necesitas al menos una deuda y una cuenta.")
        else:
            opts_d = {f"{r.acreedor} — debes {money(r.saldo)}": r
                      for r in deu.itertuples()}
            opts_c = {f"{r.nombre} — disponible {money(r.saldo)}": r
                      for r in cuentas.itertuples()}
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
                        run_many([
                            ("UPDATE deudas SET saldo = saldo - :m WHERE id = :d",
                             {"m": monto, "d": int(d.id)}),
                            ("""INSERT INTO abonos_deuda (deuda_id, cuenta_id, fecha, monto)
                                VALUES (:d, :c, :f, :m)""",
                             {"d": int(d.id), "c": int(c.id), "f": fecha, "m": monto}),
                            ("""INSERT INTO movimientos
                                (cuenta_id, fecha, tipo, monto, categoria, descripcion)
                                VALUES (:c, :f, 'gasto', :m, 'Pago de deuda', :desc)""",
                             {"c": int(c.id), "f": fecha, "m": monto,
                              "desc": f"Abono a {d.acreedor}"}),
                        ])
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

    # --- Editar ---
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

    # --- Historial ---
    h = query("""
        SELECT a.fecha, d.acreedor, c.nombre AS cuenta, a.monto
        FROM abonos_deuda a
        JOIN deudas d ON d.id = a.deuda_id
        LEFT JOIN cuentas c ON c.id = a.cuenta_id
        ORDER BY a.fecha DESC, a.id DESC LIMIT 30
    """)
    if not h.empty:
        seccion("Últimos abonos")
        h["monto"] = h["monto"].astype(float)
        h["fecha"] = pd.to_datetime(h["fecha"])
        st.dataframe(
            h, hide_index=True, use_container_width=True,
            column_config={
                "monto": st.column_config.NumberColumn("Monto", format="$%.2f"),
                "fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
            })
