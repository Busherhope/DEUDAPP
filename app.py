import streamlit as st
import pandas as pd
from datetime import date
from sqlalchemy import create_engine, text

st.set_page_config(page_title="Mis Cuentas", page_icon="💰", layout="wide")

CATEGORIAS = ["Comida", "Transporte", "Servicios", "Salud", "Escuela",
              "Ocio", "Ropa", "Hogar", "Otros"]
TIPOS_CUENTA = ["Débito", "Efectivo", "Otro"]


# ---------- Base de datos ----------
@st.cache_resource
def get_engine():
    return create_engine(st.secrets["db_url"], pool_pre_ping=True)


def run(sql, params=None):
    with get_engine().begin() as conn:
        conn.execute(text(sql), params or {})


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
            tipo TEXT NOT NULL,            -- 'ingreso' o 'gasto'
            monto NUMERIC(12,2) NOT NULL,
            categoria TEXT,
            descripcion TEXT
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


def money(x):
    return f"${x:,.2f}"


init_db()

# ---------- Navegación ----------
pagina = st.sidebar.radio(
    "Menú", ["Resumen", "Registrar", "Movimientos", "Cuentas", "Deudas"]
)

# ---------- Resumen ----------
if pagina == "Resumen":
    st.title("💰 Resumen")
    df = saldos()
    if df.empty:
        st.info("Aún no tienes cuentas. Crea una en la sección **Cuentas**.")
    else:
        st.metric("Total disponible", money(df["saldo"].sum()))

        por_tipo = df.groupby("tipo")["saldo"].sum()
        cols = st.columns(max(len(por_tipo), 1))
        for col, (tipo, total) in zip(cols, por_tipo.items()):
            col.metric(tipo, money(total))

        st.subheader("Por cuenta")
        vista = df[["nombre", "tipo", "saldo"]].copy()
        vista["saldo"] = vista["saldo"].map(money)
        st.dataframe(vista, hide_index=True, use_container_width=True)

        st.subheader("Gastos de este mes por categoría")
        g = query("""
            SELECT COALESCE(categoria, 'Sin categoría') AS categoria,
                   SUM(monto) AS total
            FROM movimientos
            WHERE tipo = 'gasto'
              AND categoria <> 'Transferencia'
              AND date_trunc('month', fecha) = date_trunc('month', CURRENT_DATE)
            GROUP BY 1 ORDER BY 2 DESC
        """)
        if g.empty:
            st.caption("Sin gastos registrados este mes.")
        else:
            g["total"] = g["total"].astype(float)
            st.bar_chart(g.set_index("categoria"))
            st.metric("Total gastado en el mes", money(g["total"].sum()))

# ---------- Registrar ----------
elif pagina == "Registrar":
    st.title("➕ Registrar")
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
                        st.success("Movimiento guardado ✅")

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
                        st.success("Transferencia registrada ✅")

# ---------- Movimientos ----------
elif pagina == "Movimientos":
    st.title("📒 Movimientos")
    cuentas = saldos()
    opciones = ["Todas"] + list(cuentas["nombre"])
    filtro = st.selectbox("Cuenta", opciones)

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
        st.dataframe(mov, hide_index=True, use_container_width=True)

        st.subheader("Eliminar un movimiento")
        id_borrar = st.number_input("ID del movimiento", min_value=0, step=1)
        if st.button("Eliminar"):
            run("DELETE FROM movimientos WHERE id = :i", {"i": int(id_borrar)})
            st.success("Eliminado (si el ID existía).")
            st.rerun()

# ---------- Cuentas ----------
elif pagina == "Cuentas":
    st.title("🏦 Cuentas")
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
                    st.success("Cuenta creada ✅")
                except Exception:
                    st.error("Ya existe una cuenta con ese nombre.")

    df = saldos()
    if not df.empty:
        vista = df[["nombre", "tipo", "saldo"]].copy()
        vista["saldo"] = vista["saldo"].map(money)
        st.dataframe(vista, hide_index=True, use_container_width=True)

# ---------- Deudas ----------
elif pagina == "Deudas":
    st.title("📉 Deudas")
    st.info("Esta sección la armamos al final. 🚧")