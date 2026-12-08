"""SisDifusos: calculadora difusa de propinas para una cafetería.

Aplicación principal de Streamlit con navegación tipo tableta. Integra las
cinco unidades del temario:

* U1: datos y principio de incompatibilidad de Zadeh.
* U2: conjuntos difusos y funciones de membresía.
* U3: reglas difusas IF-THEN y composición Max-Min / Max-Product.
* U4: inferencia Mamdani y Sugeno.
* U5: agrupamiento difuso Fuzzy C-Means.

La interfaz no contiene lógica difusa propia: delega los cálculos en los
módulos ``data_manager``, ``fuzzy_logic`` y ``fuzzy_clustering``. La sección
de reportes utiliza ``report_generator``, ``pptx_generator`` y
``didactic_report`` para producir documentos descargables sin modificar la
base de datos.
"""

import io
import os

import matplotlib

# Backend no interactivo: evita errores al generar figuras en un servidor.
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from engine import data_manager as dm
from engine import fuzzy_clustering as fc
from engine import fuzzy_logic as fl

# set_page_config debe ser el primer comando de Streamlit de la aplicación.
st.set_page_config(
    page_title="SisDifusos - Cafetería",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

PROJECT_AUTHOR = "Lic. Raygoza Flores Gabriel"
PROJECT_EMAIL = "lm26210061@tectijuana.edu.mx"
SUBJECT = "Sistemas Difusos Inteligentes"
PROFESSOR = "Dr. Oscar Castillo López"

NAV_ITEMS = (
    ("inicio", "☕ Inicio"),
    ("datos", "📊 Datos"),
    ("conjuntos", "🧠 Conjuntos (U2)"),
    ("reglas", "🔗 Reglas (U3)"),
    ("inferencia", "⚙️ Inferencia (U4)"),
    ("clusters", "🔮 Clústeres (U5)"),
    ("reportes", "📄 Reportes"),
)
NAV_IDS = {tab_id for tab_id, _ in NAV_ITEMS}

CSS = """
:root {
    --sd-cream: #FDFBF7;
    --sd-cream-deep: #F5EFE6;
    --sd-espresso: #3E2723;
    --sd-espresso-soft: #5D4037;
    --sd-matcha: #4CAF50;
    --sd-matcha-dark: #2E7D32;
    --sd-latte: #D4A373;
    --sd-latte-soft: #EAD8C2;
    --sd-ink: #2B1B17;
    --sd-muted: #7A6258;
    --sd-card: #FFFDF9;
}

html, body, [class*="css"] {
    font-family: "Segoe UI", "Trebuchet MS", Arial, sans-serif;
}

.stApp {
    background:
        radial-gradient(circle at 100% 0%, rgba(212, 163, 115, 0.18), transparent 26rem),
        radial-gradient(circle at 0% 100%, rgba(76, 175, 80, 0.09), transparent 24rem),
        var(--sd-cream);
    color: var(--sd-ink);
}

[data-testid="stHeader"] {
    background: rgba(253, 251, 247, 0.92);
    backdrop-filter: blur(10px);
    border-bottom: 1px solid rgba(62, 39, 35, 0.08);
}

[data-testid="stMainBlockContainer"] {
    max-width: 1480px;
    padding-top: 2.5rem;
    padding-bottom: 3rem;
}

/* Espacio superior para evitar que la barra de Deploy tape los botones */
[data-testid="stAppViewContainer"] > section:nth-child(1) {
    padding-top: 4rem;
}
.block-container {
    padding-top: 2.5rem;
}

/* Streamlit 1.67 no renderiza section:nth-child(1); en ese caso se suma
   el espacio de 4rem directamente al contenedor principal. */
[data-testid="stAppViewContainer"]:not(:has(> section:nth-child(1)))
    [data-testid="stMainBlockContainer"] {
    padding-top: 6.5rem;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, var(--sd-espresso) 0%, #2A1916 100%);
    border-right: 3px solid var(--sd-latte);
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] strong,
[data-testid="stSidebar"] li,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    color: #FFF8F0;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: var(--sd-latte-soft);
    letter-spacing: 0.01em;
}

[data-testid="stSidebar"] .stButton > button {
    background: var(--sd-latte);
    color: var(--sd-espresso);
    border: 1px solid #E7C9A7;
    font-weight: 700;
}

[data-testid="stSidebar"] .stButton > button:hover {
    background: #E3BC93;
    border-color: #FFFFFF;
    color: var(--sd-espresso);
}

[data-testid="stSidebar"] .stButton > button span,
[data-testid="stSidebar"] .stButton > button p {
    color: var(--sd-espresso) !important;
}

[data-testid="stSidebar"] hr {
    border-color: rgba(234, 216, 194, 0.24);
}

[data-testid="stSidebar"] img {
    background: #FFFFFF;
    border-radius: 10px;
    padding: 0.4rem;
    box-shadow: 0 5px 16px rgba(0, 0, 0, 0.22);
}

h1, h2, h3, h4 {
    color: var(--sd-espresso);
    letter-spacing: -0.01em;
}

p, li, label {
    color: var(--sd-ink);
}

/* ------------------------------------------------------------- Hero */
.sd-hero,
.st-key-inicio_hero {
    position: relative;
    overflow: hidden;
    margin: 0.25rem 0 1.4rem;
    padding: 2rem 2.2rem 1.9rem;
    border: 1px solid rgba(212, 163, 115, 0.55);
    border-radius: 22px;
    background:
        radial-gradient(circle at 88% 12%, rgba(212, 163, 115, 0.30), transparent 17rem),
        linear-gradient(125deg, #3E2723 0%, #4E342E 58%, #2E7D32 145%);
    box-shadow: 0 18px 42px rgba(62, 39, 35, 0.22);
    color: #FFF8F0;
}

.st-key-inicio_hero [data-testid="stHorizontalBlock"] {
    align-items: flex-start;
}

.st-key-inicio_hero [data-testid="stImage"] {
    display: flex;
    justify-content: flex-end;
}

.st-key-inicio_hero [data-testid="stImage"] img {
    width: 45px !important;
    height: auto !important;
    box-sizing: border-box;
    border-radius: 8px;
    background: #FFFFFF;
    padding: 0.16rem;
}

.sd-hero::after,
.st-key-inicio_hero::after {
    content: "";
    position: absolute;
    right: -80px;
    bottom: -120px;
    width: 280px;
    height: 280px;
    border: 2px solid rgba(212, 163, 115, 0.35);
    border-radius: 50%;
    pointer-events: none;
}

.sd-kicker {
    margin-bottom: 0.35rem;
    color: var(--sd-latte-soft);
    font-size: 0.76rem;
    font-weight: 800;
    letter-spacing: 0.19em;
    text-transform: uppercase;
}

.sd-hero h1,
.st-key-inicio_hero h1 {
    margin: 0;
    color: #FFF8F0;
    font-size: clamp(2rem, 4vw, 3.1rem);
    line-height: 1.06;
}

.sd-hero p.sd-subtitle,
.st-key-inicio_hero p.sd-subtitle {
    max-width: 900px;
    margin: 0.7rem 0 0;
    color: #F5E9DD;
    font-size: clamp(1rem, 1.5vw, 1.18rem);
    line-height: 1.5;
}

/* --------------------------------------------------- Marca del sidebar */
.st-key-sidebar_brand {
    margin-bottom: 0.9rem;
    padding: 0.75rem;
    border: 1px solid #D4A373;
    border-radius: 12px;
    background: #FDFBF7;
}

.st-key-sidebar_brand [data-testid="stHorizontalBlock"] {
    align-items: center;
    gap: 0.35rem;
}

.st-key-sidebar_brand [data-testid="stImage"] {
    display: flex;
    justify-content: center;
}

.st-key-sidebar_brand [data-testid="stImage"] img {
    width: 60px !important;
    height: auto !important;
    box-sizing: border-box;
    padding: 0.25rem;
    border-radius: 8px;
    background: #FFFFFF;
    box-shadow: 0 3px 9px rgba(62, 39, 35, 0.16);
}

.st-key-sidebar_brand [data-testid="stMarkdownContainer"] {
    margin-top: 0.35rem;
    text-align: center;
}

.st-key-sidebar_brand [data-testid="stMarkdownContainer"] p {
    margin: 0;
    color: var(--sd-espresso) !important;
    font-size: 0.72rem;
    line-height: 1.4;
}

.st-key-sidebar_brand [data-testid="stMarkdownContainer"] strong {
    color: var(--sd-espresso) !important;
    font-size: 1.08rem;
    letter-spacing: 0.01em;
}

.sd-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
    margin-top: 1rem;
}

.sd-tag {
    display: inline-block;
    padding: 0.28rem 0.72rem;
    border: 1px solid rgba(234, 216, 194, 0.55);
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.08);
    color: #FFF8F0;
    font-size: 0.78rem;
    font-weight: 650;
}
"""

CSS += """
/* ---------------------------------------------------- Barra de navegación */
.st-key-nav_bar {
    margin-bottom: 0.9rem;
    padding: 0.42rem;
    border: 1px solid rgba(62, 39, 35, 0.12);
    border-radius: 18px;
    background: rgba(255, 253, 249, 0.88);
    box-shadow: 0 8px 24px rgba(62, 39, 35, 0.07);
    backdrop-filter: blur(8px);
}

.st-key-nav_bar [data-testid="stHorizontalBlock"] {
    gap: 0.4rem;
}

.st-key-nav_bar .stButton > button {
    min-height: 3.15rem;
    border-radius: 13px;
    font-weight: 750;
    letter-spacing: 0.005em;
    transition:
        transform 0.15s ease,
        box-shadow 0.15s ease,
        background 0.15s ease,
        border-color 0.15s ease;
}

.st-key-nav_bar .stButton > button[kind="secondary"] {
    background: transparent;
    color: var(--sd-espresso);
    border: 1px solid rgba(62, 39, 35, 0.14);
}

.st-key-nav_bar .stButton > button[kind="secondary"]:hover {
    background: var(--sd-cream-deep);
    border-color: var(--sd-latte);
    color: var(--sd-espresso);
    transform: translateY(-1px);
}

.st-key-nav_bar .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, var(--sd-matcha) 0%, var(--sd-matcha-dark) 100%);
    color: #FFFFFF;
    border: 1px solid var(--sd-matcha-dark);
    box-shadow: 0 7px 16px rgba(46, 125, 50, 0.26);
}

.st-key-nav_bar .stButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #5BBE60 0%, #2E7D32 100%);
    color: #FFFFFF;
    transform: translateY(-1px);
}
"""


CSS += """
/* ------------------------------------------------- Botones y controles */
.stButton > button[kind="primary"] {
    background: var(--sd-matcha);
    border-color: var(--sd-matcha-dark);
    color: #FFFFFF;
    font-weight: 700;
}

.stButton > button[kind="primary"]:hover {
    background: var(--sd-matcha-dark);
    border-color: var(--sd-matcha-dark);
    color: #FFFFFF;
}

.stButton > button p,
.stButton > button span,
.stDownloadButton > button p,
.stDownloadButton > button span {
    color: inherit;
}

.stButton > button:focus-visible,
.stDownloadButton > button:focus-visible {
    outline: 3px solid rgba(76, 175, 80, 0.35);
    outline-offset: 2px;
}

[data-testid="stMetric"] {
    padding: 0.45rem 0.8rem;
    border: 1px solid rgba(62, 39, 35, 0.10);
    border-radius: 16px;
    background: var(--sd-card);
    box-shadow: 0 6px 18px rgba(62, 39, 35, 0.05);
}

[data-testid="stMetricValue"] {
    color: var(--sd-espresso);
}

[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] p {
    color: var(--sd-muted);
}

[data-testid="stCaptionContainer"] p {
    color: var(--sd-muted);
}

[data-testid="stDataFrame"] {
    border: 1px solid rgba(62, 39, 35, 0.10);
    border-radius: 14px;
    overflow: hidden;
}

[data-testid="stExpander"] {
    border: 1px solid rgba(62, 39, 35, 0.10);
    border-radius: 14px;
    background: rgba(255, 253, 249, 0.72);
}

[data-baseweb="slider"] [role="slider"] {
    background-color: var(--sd-matcha);
    border-color: var(--sd-matcha-dark);
}

/* --------------------------------------------------- Tarjetas y detalles */
.sd-intro {
    max-width: 1000px;
    color: var(--sd-ink);
    font-size: 1.02rem;
    line-height: 1.6;
}

.sd-unit-card {
    height: 100%;
    padding: 1rem 1.05rem;
    border: 1px solid rgba(62, 39, 35, 0.10);
    border-left: 5px solid var(--sd-latte);
    border-radius: 15px;
    background: var(--sd-card);
    box-shadow: 0 6px 18px rgba(62, 39, 35, 0.05);
}

.sd-unit-card.matcha {
    border-left-color: var(--sd-matcha);
}

.sd-unit-card h4 {
    margin: 0 0 0.35rem;
    color: var(--sd-espresso);
    font-size: 1.02rem;
}

.sd-unit-card p {
    margin: 0;
    color: var(--sd-muted);
    line-height: 1.45;
}

.sd-footer {
    margin-top: 2rem;
    padding-top: 1rem;
    border-top: 1px solid rgba(62, 39, 35, 0.10);
    color: var(--sd-muted);
    font-size: 0.8rem;
    text-align: center;
}

/* Transición suave al cambiar de sección. */
[class*="st-key-tab_content_"] {
    animation: sd-fade 0.22s ease-out;
}

@keyframes sd-fade {
    from {
        opacity: 0;
        transform: translateY(4px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}
"""

CSS += """
[data-testid="stSidebar"] [data-testid="stMetric"] {
    background: rgba(255, 255, 255, 0.10);
    border-color: rgba(234, 216, 194, 0.24);
    box-shadow: none;
}

[data-testid="stSidebar"] [data-testid="stMetricValue"] {
    color: #FFF8F0;
}

[data-testid="stSidebar"] [data-testid="stMetricLabel"],
[data-testid="stSidebar"] [data-testid="stMetricLabel"] p {
    color: var(--sd-latte-soft);
}
"""

CSS += """
html {
    scroll-behavior: smooth;
}

body {
    background: var(--sd-cream);
}

[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
    background: transparent;
}

::selection {
    background: rgba(212, 163, 115, 0.42);
    color: var(--sd-espresso);
}

@media (max-width: 900px) {
    .sd-hero {
        padding: 1.4rem 1.25rem;
        border-radius: 18px;
    }

    [data-testid="stMainBlockContainer"] {
        padding-top: 0.8rem;
    }

    .st-key-nav_bar .stButton > button {
        min-height: 2.9rem;
        font-size: 0.82rem;
    }
}
"""

CSS += """
/* ------------------------------------------------ Gestión de datos (U1) */
.st-key-datos_gestion [data-baseweb="tab-list"] {
    gap: 0.3rem;
    padding-bottom: 0.35rem;
    border-bottom: 1px solid rgba(62, 39, 35, 0.12);
}

.st-key-datos_gestion [data-baseweb="tab"] {
    height: auto;
    padding: 0.55rem 0.8rem;
    border-radius: 11px 11px 0 0;
    color: var(--sd-espresso);
    font-weight: 650;
}

.st-key-datos_gestion [data-baseweb="tab"]:hover {
    background: var(--sd-cream-deep);
}

.st-key-datos_gestion [aria-selected="true"] {
    color: var(--sd-matcha-dark);
    background: rgba(76, 175, 80, 0.10);
}

.st-key-datos_gestion [data-baseweb="tab-highlight"] {
    background: var(--sd-matcha);
}

.st-key-datos_gestion [data-testid="stFileUploaderDropzone"] {
    border: 1px dashed var(--sd-latte);
    border-radius: 14px;
    background: var(--sd-card);
}

.st-key-datos_gestion [data-testid="stMetric"] {
    background: linear-gradient(
        135deg,
        var(--sd-card) 0%,
        var(--sd-cream-deep) 100%
    );
}
"""


@st.cache_data(ttl=300, show_spinner=False)
def _load_tickets():
    """Carga los tickets desde Supabase o el CSV, con caché de cinco minutos."""
    return dm.load_data()


def _init_state():
    """Inicializa las claves de sesión de navegación, U4, U5 y reportes."""
    st.session_state.setdefault("active_tab", "inicio")
    st.session_state.setdefault("evaluacion", None)
    st.session_state.setdefault("fcm_result", None)
    st.session_state.setdefault("fpc_fig", None)
    st.session_state.setdefault("load_error", None)
    st.session_state.setdefault("reporte_pdf_bytes", None)
    st.session_state.setdefault("reporte_seminario_bytes", None)
    st.session_state.setdefault("reporte_didactico_bytes", None)
    st.session_state.setdefault("presentacion_pptx_bytes", None)
    st.session_state.setdefault("presentacion_pdf_bytes", None)


def _inject_styles():
    """Inyecta la paleta y los estilos de la interfaz tipo tableta."""
    st.html(f"<style>{CSS}</style>")


def _mean_value(df, column):
    """Calcula el promedio de una columna numérica sin fallar con datos vacíos."""
    if df is None or df.empty or column not in df.columns:
        return None
    values = pd.to_numeric(df[column], errors="coerce").dropna()
    return float(values.mean()) if not values.empty else None


def _mean_text(df, column, suffix=""):
    """Formatea el promedio de una columna para mostrarlo en una métrica."""
    value = _mean_value(df, column)
    return "—" if value is None else f"{value:.2f}{suffix}"


def _ensure_data():
    """Carga los datos una sola vez por sesión y conserva el error si falla."""
    if "df" not in st.session_state:
        with st.spinner("Cargando tickets de la cafetería..."):
            df, error = _load_tickets()
        st.session_state["df"] = df
        st.session_state["load_error"] = error
    return st.session_state.get("df"), st.session_state.get("load_error")


def _clear_fcm_result():
    """Cierra y elimina la figura FCM almacenada en la sesión."""
    result = st.session_state.pop("fcm_result", None)
    if isinstance(result, dict):
        figure = result.get("figure")
        if figure is not None:
            plt.close(figure)


def _clear_fpc_figure():
    """Cierra y elimina la figura de la curva FPC almacenada en la sesión."""
    figure = st.session_state.pop("fpc_fig", None)
    if figure is not None:
        plt.close(figure)


def _clear_evaluacion():
    """Cierra y elimina la evaluación U4 almacenada en la sesión."""
    result = st.session_state.pop("evaluacion", None)
    if isinstance(result, dict):
        figure = result.get("figure")
        if figure is not None:
            plt.close(figure)


def _clear_reportes():
    """Elimina los documentos generados cuando cambia el dataset."""
    for key in (
        "reporte_pdf_bytes",
        "reporte_seminario_bytes",
        "reporte_didactico_bytes",
        "presentacion_pptx_bytes",
        "presentacion_pdf_bytes",
        "presentacion_seminario_bytes",
    ):
        st.session_state.pop(key, None)


def _invalidar_datos():
    """Invalida la caché y los resultados que dependen del dataset."""
    _clear_fcm_result()
    _clear_fpc_figure()
    _clear_reportes()
    _load_tickets.clear()
    st.session_state.pop("df", None)
    st.session_state["load_error"] = None


def _reload_data():
    """Callback del botón lateral para refrescar los datos y limpiar la U5."""
    _invalidar_datos()
    st.session_state["flash"] = (
        "Datos recargados desde Supabase o desde el respaldo CSV."
    )


def _set_active_tab(tab_id):
    """Guarda la sección activa sin recargar el navegador."""
    st.session_state["active_tab"] = tab_id


def _render_nav():
    """Dibuja siete botones grandes que ocupan el ancho de la sección."""
    active = st.session_state.get("active_tab", "inicio")
    if active not in NAV_IDS:
        active = "inicio"
        st.session_state["active_tab"] = active

    with st.container(key="nav_bar"):
        columns = st.columns(len(NAV_ITEMS), gap="xsmall", wrap=False)
        for column, (tab_id, label) in zip(columns, NAV_ITEMS):
            with column:
                st.button(
                    label,
                    key=f"nav_{tab_id}",
                    type="primary" if tab_id == active else "secondary",
                    on_click=_set_active_tab,
                    args=(tab_id,),
                    width="stretch",
                )


def _render_sidebar(df):
    """Muestra los logos institucionales, el estado de los datos y recarga."""
    with st.sidebar:
        with st.container(key="sidebar_brand"):
            logo_columns = st.columns(2)
            for column, filename, alt in (
                (logo_columns[0], "logo_tecnm_virtual.png", "TecNM Virtual"),
                (
                    logo_columns[1],
                    "logo_maestria_ia.png",
                    "Maestría en Inteligencia Artificial",
                ),
            ):
                path = os.path.join(ASSETS_DIR, filename)
                if os.path.isfile(path):
                    with column:
                        st.image(path, width=60, alt=f"Logotipo de {alt}")

            st.markdown("**SisDifusos**  \nPropinas con Lógica Difusa")

        st.markdown("---")
        st.markdown(
            "**Proyecto:**  \n"
            "Calculadora difusa de propinas para una cafetería"
        )
        st.markdown(f"**Autor:** {PROJECT_AUTHOR}")
        st.markdown(f"**Correo:** {PROJECT_EMAIL}")
        st.markdown(f"**Materia:** {SUBJECT}")
        st.markdown(f"**Docente:** {PROFESSOR}")
        st.markdown("---")

        total = len(df) if isinstance(df, pd.DataFrame) else 0
        st.metric("Tickets cargados", f"{total:,}")
        st.button(
            "🔄 Actualizar datos",
            key="sidebar_reload",
            width="stretch",
            on_click=_reload_data,
        )
        st.caption(
            "Fuente principal: Supabase.  \n"
            "Respaldo local: `data/tickets_cafeteria.csv`."
        )


def _unit_card(title, description, matcha=False):
    """Muestra una tarjeta estática para presentar una unidad del temario."""
    class_name = "sd-unit-card matcha" if matcha else "sd-unit-card"
    st.markdown(
        f'<div class="{class_name}"><h4>{title}</h4>'
        f"<p>{description}</p></div>",
        unsafe_allow_html=True,
    )


def _render_inicio(df):
    """Portada con el resumen del proyecto y los módulos disponibles."""
    with st.container(key="inicio_hero"):
        col_texto, col_logo_tecnm, col_logo_maestria = st.columns(
            [5, 1, 1],
            gap="small",
            vertical_alignment="top",
        )
        with col_texto:
            st.html(
                """
                <div class="sd-kicker">
                    Sistemas Difusos Inteligentes · Unidades 1 a 5
                </div>
                <h1>☕ SisDifusos</h1>
                <p class="sd-subtitle">
                    Un sistema difuso para estimar la propina de una cafetería a
                    partir de la calidad del producto y del servicio.
                </p>
                <div class="sd-tags">
                    <span class="sd-tag">U1 · Datos</span>
                    <span class="sd-tag">U2 · Conjuntos difusos</span>
                    <span class="sd-tag">U3 · Reglas</span>
                    <span class="sd-tag">U4 · Inferencia</span>
                    <span class="sd-tag">U5 · Fuzzy C-Means</span>
                </div>
                """
            )

        for column, filename, alt in (
            (col_logo_tecnm, "logo_tecnm_virtual.png", "TecNM Virtual"),
            (
                col_logo_maestria,
                "logo_maestria_ia.png",
                "Maestría en Inteligencia Artificial",
            ),
        ):
            path = os.path.join(ASSETS_DIR, filename)
            if os.path.isfile(path):
                with column:
                    st.image(path, width=45, alt=f"Logotipo de {alt}")

    total = len(df) if isinstance(df, pd.DataFrame) else 0
    col_tickets, col_producto, col_servicio, col_propina = st.columns(4)
    col_tickets.metric("Tickets en el dataset", f"{total:,}")
    col_producto.metric(
        "Calidad promedio del producto",
        _mean_text(df, "Calidad_Producto", " / 10"),
    )
    col_servicio.metric(
        "Calidad promedio del servicio",
        _mean_text(df, "Calidad_Servicio", " / 10"),
    )
    col_propina.metric(
        "Propina real promedio",
        _mean_text(df, "Propina_Real_Simulada", " %"),
    )

    promedio_mamdani = _mean_value(df, "Propina_Mamdani")
    if promedio_mamdani is None or abs(promedio_mamdani) < 1e-12:
        st.caption(
            "Las columnas de propina difusa aún están en 0. Se poblarán al "
            "ejecutar la inferencia de la Unidad 4."
        )

    st.subheader("Un recorrido por el sistema")
    st.write(
        "La aplicación avanza de los datos crudos a una propina estimada. "
        "Cada unidad añade una capa de interpretación difusa y la Unidad 5 "
        "busca grupos naturales de tickets."
    )

    fila_1 = st.columns(3)
    with fila_1[0]:
        _unit_card(
            "📝 U1 · Datos",
            "Tickets con calidad de producto y servicio en escala de 0 a 10, "
            "almacenados en Supabase con respaldo CSV.",
        )
    with fila_1[1]:
        _unit_card(
            "🧠 U2 · Conjuntos difusos",
            "Variables lingüísticas baja, media y alta con funciones de "
            "membresía trapezoidales y triangulares.",
        )
    with fila_1[2]:
        _unit_card(
            "🔗 U3 · Reglas difusas",
            "Base de reglas IF-THEN y composición Max-Min o Max-Product para "
            "combinar las calidades.",
        )

    fila_2 = st.columns(3)
    with fila_2[0]:
        _unit_card(
            "⚙️ U4 · Inferencia",
            "Mamdani y Sugeno con desdifusificación por centroide para obtener "
            "la propina estimada.",
        )
    with fila_2[1]:
        _unit_card(
            "🔮 U5 · Clústeres",
            "Fuzzy C-Means agrupa los tickets y el FPC ayuda a valorar la "
            "calidad de la partición.",
            matcha=True,
        )
    with fila_2[2]:
        _unit_card(
            "☕ Flujo completo",
            "Datos → conjuntos → reglas → inferencia → agrupamiento. La barra "
            "superior permite saltar entre secciones en cualquier momento.",
            matcha=True,
        )


def _render_formulario_manual(df):
    """Formulario para registrar un ticket con calidades manuales."""
    st.markdown("#### Captura manual de un ticket")
    st.write(
        "Define las calidades del producto y del servicio. La propina real "
        "simulada se calcula en tiempo real con la misma fórmula del dataset."
    )

    col_producto, col_servicio = st.columns(2)
    with col_producto:
        producto = st.slider(
            "Calidad_Producto",
            min_value=0.0,
            max_value=10.0,
            value=5.0,
            step=0.1,
            key="datos_manual_producto",
        )
    with col_servicio:
        servicio = st.slider(
            "Calidad_Servicio",
            min_value=0.0,
            max_value=10.0,
            value=5.0,
            step=0.1,
            key="datos_manual_servicio",
        )

    propina_real = ((producto + servicio) / 2.0) * 2.5
    col_metrica, col_formula = st.columns([1, 2])
    with col_metrica:
        st.metric(
            "Propina_Real_Simulada",
            f"{propina_real:.2f} %",
        )
    with col_formula:
        st.caption(
            "Fórmula: `((Calidad_Producto + Calidad_Servicio) / 2) * 2.5`."
        )
        st.caption(f"ID sugerido: `{dm.next_id(df)}`")

    if st.button(
        "💾 Guardar ticket",
        key="datos_guardar_manual",
        type="primary",
        width="stretch",
    ):
        record = {
            "ID_Ticket": dm.next_id(df),
            "Calidad_Producto": producto,
            "Calidad_Servicio": servicio,
            "Propina_Real_Simulada": round(propina_real, 2),
        }
        errors = dm.validate_record(record)
        if errors:
            st.error(
                "No se puede guardar el ticket: " + " ".join(errors),
                icon=":material/error:",
            )
        else:
            ok, error = dm.save_record(record)
            if ok:
                st.session_state["flash"] = (
                    f"Ticket {record['ID_Ticket']} guardado correctamente."
                )
                _invalidar_datos()
                st.rerun()
            else:
                st.error(
                    f"No se pudo guardar el ticket: {error}",
                    icon=":material/error:",
                )


def _read_uploaded_file(uploaded):
    """Lee un archivo CSV o XLSX subido desde la interfaz."""
    if uploaded is None:
        return None

    name = str(getattr(uploaded, "name", "")).lower()
    try:
        content = uploaded.getvalue()
        if name.endswith(".csv"):
            frame = pd.read_csv(io.BytesIO(content))
        elif name.endswith(".xlsx"):
            frame = pd.read_excel(
                io.BytesIO(content),
                engine="openpyxl",
            )
        else:
            st.error(
                "Formato no soportado. Usa un archivo CSV o XLSX.",
                icon=":material/error:",
            )
            return None
    except Exception as exc:
        st.error(
            f"No se pudo leer el archivo: {exc}",
            icon=":material/error:",
        )
        return None

    if not isinstance(frame, pd.DataFrame) or frame.empty:
        st.warning(
            "El archivo no contiene filas para importar.",
            icon=":material/table_rows:",
        )
        return None
    return frame


def _render_carga_archivo():
    """Carga masiva de tickets desde CSV o Excel."""
    st.markdown("#### Importación masiva")
    st.write(
        "Sube un archivo con el esquema de la base. Los registros se "
        "insertan por lotes de 500 filas y se actualiza el respaldo local."
    )

    uploaded = st.file_uploader(
        "Selecciona un archivo CSV o XLSX",
        type=["csv", "xlsx"],
        key="datos_file_uploader",
    )
    if uploaded is None:
        st.caption(
            "El archivo debe incluir las columnas: "
            + ", ".join(f"`{column}`" for column in dm.COLUMNS)
            + "."
        )
        return

    file_df = _read_uploaded_file(uploaded)
    if file_df is None:
        return

    st.markdown("#### Vista previa")
    st.dataframe(
        file_df.head(),
        width="stretch",
        hide_index=True,
        alt="Vista previa de las primeras filas del archivo",
    )

    missing = [
        column for column in dm.COLUMNS if column not in file_df.columns
    ]
    if missing:
        st.error(
            "Faltan columnas obligatorias: " + ", ".join(missing) + ".",
            icon=":material/error:",
        )
        return

    duplicados = int(file_df["ID_Ticket"].duplicated().sum())
    if duplicados:
        st.warning(
            f"El archivo tiene {duplicados:,} ID(s) repetido(s). Se "
            "conservará la última fila de cada ID.",
            icon=":material/content_copy:",
        )
    else:
        st.success(
            f"{len(file_df):,} fila(s) listas para importar.",
            icon=":material/check_circle:",
        )

    if st.button(
        "🚀 Inyectar a Supabase",
        key="datos_inyectar_archivo",
        type="primary",
        width="stretch",
    ):
        with st.spinner("Insertando registros por lotes..."):
            ok, error, insertados = dm.bulk_insert(file_df)
        if ok:
            st.session_state["flash"] = (
                f"{insertados:,} ticket(s) importados correctamente."
            )
            _invalidar_datos()
            st.rerun()
        else:
            st.error(
                f"No se pudo completar la importación: {error}",
                icon=":material/error:",
            )


def _render_generar_sinteticos(df, n_actual):
    """Genera tickets sintéticos y los inserta en la base."""
    st.markdown("#### Generador de tickets sintéticos")
    st.write(
        "Crea calidades aleatorias en la escala 0-10 y calcula la propina "
        "real simulada. Los IDs se continúan a partir del último ticket."
    )

    cantidad = st.slider(
        "Cantidad de tickets:",
        min_value=1,
        max_value=dm.MAX_REGISTROS,
        value=100,
        step=1,
        key="datos_sint_cantidad",
    )
    if n_actual >= 0:
        restantes = max(dm.MAX_REGISTROS - n_actual, 0)
        st.caption(
            f"Capacidad restante: **{restantes:,}** de "
            f"{dm.MAX_REGISTROS:,} tickets."
        )

    if st.button(
        "🧪 Generar e Insertar",
        key="datos_generar_sinteticos",
        type="primary",
        width="stretch",
    ):
        if n_actual >= 0 and n_actual + cantidad > dm.MAX_REGISTROS:
            st.error(
                "La operación superaría el máximo de "
                f"{dm.MAX_REGISTROS:,} registros. Reduce la cantidad o "
                "normaliza primero la base.",
                icon=":material/error:",
            )
        else:
            try:
                df_sint = dm.generar_datos_sinteticos(cantidad)
                inicio = int(dm.next_id(df).rsplit("-", 1)[-1])
                df_sint["ID_Ticket"] = [
                    f"TICKET-{inicio + index:05d}"
                    for index in range(cantidad)
                ]
            except Exception as exc:
                st.error(
                    f"No se pudieron generar los tickets: {exc}",
                    icon=":material/error:",
                )
            else:
                with st.spinner("Insertando tickets sintéticos..."):
                    ok, error, insertados = dm.bulk_insert(df_sint)
                if ok:
                    st.session_state["flash"] = (
                        f"{insertados:,} ticket(s) sintéticos insertados."
                    )
                    _invalidar_datos()
                    st.rerun()
                else:
                    st.error(
                        f"No se pudo insertar el lote: {error}",
                        icon=":material/error:",
                    )


def _reset_norm_confirm():
    """Desmarca la confirmación cuando cambia el objetivo."""
    st.session_state["datos_norm_confirm"] = False


def _render_normalizar(n_actual):
    """Ajusta el tamaño de la base a un número objetivo de registros."""
    if st.session_state.pop("datos_norm_reset", False):
        st.session_state["datos_norm_confirm"] = False

    st.markdown("#### Normalizar el tamaño de la base")
    st.write(
        "Conserva los tickets más antiguos y elimina los recientes, o "
        "genera sintéticos cuando faltan. La base nunca queda vacía."
    )

    if n_actual > dm.NORMALIZAR_MAX:
        valor_inicial = dm.NORMALIZAR_MAX
    elif n_actual < dm.NORMALIZAR_MIN:
        valor_inicial = min(
            max(100, dm.NORMALIZAR_MIN), dm.NORMALIZAR_MAX
        )
    else:
        valor_inicial = n_actual

    objetivo = st.slider(
        "Registros objetivo:",
        min_value=dm.NORMALIZAR_MIN,
        max_value=dm.NORMALIZAR_MAX,
        value=valor_inicial,
        step=1,
        key="datos_norm_objetivo",
        on_change=_reset_norm_confirm,
    )

    col_actual, col_objetivo, col_cambio = st.columns(3)
    col_actual.metric("Registros actuales", f"{n_actual:,}")
    col_objetivo.metric("Registros objetivo", f"{objetivo:,}")
    col_cambio.metric("Diferencia", f"{objetivo - n_actual:+,}")

    delta = objetivo - n_actual
    if delta < 0:
        st.warning(
            f"Se eliminarán {abs(delta):,} registros (los más recientes).",
            icon=":material/warning:",
        )
    elif delta > 0:
        st.info(
            f"Se agregarán {delta:,} registros sintéticos.",
            icon=":material/add_circle:",
        )
    else:
        st.success(
            "La base ya tiene el número objetivo de registros.",
            icon=":material/check_circle:",
        )

    confirmo = st.checkbox(
        f"Confirmo que quiero ajustar la base a {objetivo:,} registros",
        key="datos_norm_confirm",
    )
    if st.button(
        "⚖️ Normalizar",
        key="datos_normalizar",
        type="primary",
        width="stretch",
        disabled=not confirmo,
    ):
        with st.spinner("Ajustando la base de datos..."):
            ok, error, antes, despues, borrados, agregados = (
                dm.normalizar_a(objetivo)
            )
        if ok:
            cambios = []
            if borrados:
                cambios.append(f"{borrados:,} eliminados")
            if agregados:
                cambios.append(f"{agregados:,} agregados")
            resumen = ", ".join(cambios) if cambios else "sin cambios"
            st.session_state["flash"] = (
                f"Base normalizada: {antes:,} → {despues:,} tickets "
                f"({resumen})."
            )
            st.session_state["datos_norm_reset"] = True
            _invalidar_datos()
            st.rerun()
        else:
            st.error(
                f"No se pudo normalizar la base: {error}",
                icon=":material/error:",
            )


def _render_datos(df):
    """Gestión completa de los tickets de la cafetería."""
    st.subheader("📊 Gestión de Datos")

    if not isinstance(df, pd.DataFrame):
        df = pd.DataFrame(columns=dm.COLUMNS)

    n_actual = dm.count_records()
    if n_actual < 0:
        n_actual = len(df)
        st.caption(f"📦 Base actual: **{n_actual}** tickets")
        st.caption(
            "No se pudo consultar Supabase; se muestra el conteo del "
            "respaldo local."
        )
    else:
        st.caption(f"📦 Base actual: **{n_actual}** tickets")

    st.write(
        "Administra los tickets desde un formulario, una importación CSV o "
        "Excel, un generador sintético o el normalizador de tamaño. Cada "
        "cambio se refleja en Supabase y en el respaldo local."
    )

    with st.container(key="datos_gestion"):
        tab_manual, tab_archivo, tab_sinteticos, tab_normalizar = st.tabs(
            [
                "📝 Formulario Manual",
                "📂 Subir CSV/Excel",
                "🧪 Generar Sintéticos",
                "⚖️ Normalizar BD",
            ]
        )
        with tab_manual:
            _render_formulario_manual(df)
        with tab_archivo:
            _render_carga_archivo()
        with tab_sinteticos:
            _render_generar_sinteticos(df, n_actual)
        with tab_normalizar:
            _render_normalizar(n_actual)

    with st.expander("👀 Vista previa del dataset actual"):
        if df.empty:
            st.warning(
                "No hay tickets disponibles. Usa alguna de las pestañas "
                "anteriores para agregar registros.",
                icon=":material/database_off:",
            )
        else:
            column_config = {
                "ID_Ticket": st.column_config.TextColumn("Ticket"),
                "Calidad_Producto": st.column_config.NumberColumn(
                    "Calidad producto", format="%.2f"
                ),
                "Calidad_Servicio": st.column_config.NumberColumn(
                    "Calidad servicio", format="%.2f"
                ),
                "Propina_Mamdani": st.column_config.NumberColumn(
                    "Propina Mamdani (%)", format="%.2f"
                ),
                "Propina_MaxProduct": st.column_config.NumberColumn(
                    "Propina Max-Product (%)", format="%.2f"
                ),
                "Propina_Real_Simulada": st.column_config.NumberColumn(
                    "Propina real (%)", format="%.2f"
                ),
            }
            st.dataframe(
                df.head(100),
                width="stretch",
                hide_index=True,
                column_config=column_config,
                alt="Vista previa de los primeros cien tickets",
            )
            st.caption(
                f"Se muestran 100 de {len(df):,} tickets. "
                "Supabase es la fuente principal; si no está disponible, "
                "la app lee `data/tickets_cafeteria.csv`."
            )


def _show_static_figure(figure, alt, width="stretch"):
    """Muestra una figura de Matplotlib y libera su memoria."""
    if figure is None:
        st.warning(
            "La gráfica no se generó.",
            icon=":material/warning:",
        )
        return
    st.pyplot(figure, width=width, alt=alt)
    plt.close(figure)


def _format_interval(value):
    """Formatea un intervalo (mínimo, máximo) de una propiedad difusa."""
    if value is None:
        return "No definido"
    inicio, fin = value
    return f"[{inicio:g}, {fin:g}]"


def _render_conjuntos():
    """Sección funcional de la Unidad 2: membresías y operaciones."""
    st.subheader("🧠 Conjuntos Difusos (U2)")
    st.write(
        "Los conjuntos difusos permiten grados de pertenencia en [0,1], a "
        "diferencia de los conjuntos clásicos (0 o 1). En la cafetería, un "
        "café con 7.5 de calidad puede ser 'Regular' al 50% y 'Excelente' "
        "al 50%."
    )

    st.markdown("#### A. Funciones de membresía")
    figura = fl.plot_memberships()
    _show_static_figure(
        figura,
        "Funciones de membresía para la calidad del producto, la calidad "
        "del servicio y la propina sugerida.",
        width=900,
    )

    col_producto, col_servicio, col_propina = st.columns(3, gap="medium")
    with col_producto:
        _unit_card(
            "Calidad del producto",
            "<strong>Mala · Regular · Excelente</strong><br>"
            "Universo [0, 10].",
        )
    with col_servicio:
        _unit_card(
            "Calidad del servicio",
            "<strong>Malo · Regular · Excelente</strong><br>"
            "Universo [0, 10].",
        )
    with col_propina:
        _unit_card(
            "Propina sugerida",
            "<strong>Baja · Media · Alta</strong><br>"
            "Universo [0, 25] %.",
            matcha=True,
        )

    st.markdown("##### Propiedades de «Excelente» en Producto")
    universo = fl.get_universes()["producto"]
    tipo_mf, parametros = fl.PRODUCTO_MFS["Excelente"]
    # El cálculo de μ(x) y de las propiedades se delega en fuzzy_logic.
    membresia = fl._membership_values(universo, tipo_mf, parametros)
    propiedades = fl.calculate_properties(universo, membresia)

    tabla_propiedades = pd.DataFrame(
        [
            {
                "Propiedad": "Soporte",
                "Criterio": "μ(x) > 0",
                "Resultado": _format_interval(propiedades["soporte"]),
                "Lectura": "Valores que pertenecen en algún grado.",
            },
            {
                "Propiedad": "Núcleo",
                "Criterio": "μ(x) = 1",
                "Resultado": _format_interval(propiedades["nucleo"]),
                "Lectura": "Valores plenamente excelentes.",
            },
            {
                "Propiedad": "Corte α",
                "Criterio": "μ(x) ≥ 0.5",
                "Resultado": _format_interval(propiedades["corte_alpha"]),
                "Lectura": "Umbral nítido al 50 % de pertenencia.",
            },
            {
                "Propiedad": "Punto de cruce",
                "Criterio": "μ(x) = 0.5",
                "Resultado": (
                    "No definido"
                    if propiedades["punto_cruce"] is None
                    else f"{propiedades['punto_cruce']:g}"
                ),
                "Lectura": "Frontera entre Regular y Excelente.",
            },
        ]
    )
    st.dataframe(
        tabla_propiedades,
        width="stretch",
        hide_index=True,
        alt=(
            "Propiedades del conjunto difuso Excelente de la calidad del "
            "producto."
        ),
    )
    st.caption(
        "Calculado con `fl.calculate_properties()` sobre el universo de "
        "producto. El soporte arranca justo después de 5 (5.1 en la malla) "
        "y el núcleo en 7: por debajo de esos valores la etiqueta "
        "«Excelente» pierde pertenencia."
    )

    st.divider()
    st.markdown("#### B. Operaciones entre conjuntos difusos")
    comparacion = st.selectbox(
        "Conjuntos a comparar",
        [
            "Producto: Mala vs Excelente",
            "Servicio: Malo vs Excelente",
        ],
        key="u2_operaciones",
    )

    if comparacion.startswith("Producto"):
        universo_key = "producto"
        conjunto_a, conjunto_b = "Mala", "Excelente"
        titulo_operacion = "la calidad del producto"
    else:
        universo_key = "servicio"
        conjunto_a, conjunto_b = "Malo", "Excelente"
        titulo_operacion = "la calidad del servicio"

    figura = fl.plot_set_operations(
        universe_key=universo_key,
        set_a=conjunto_a,
        set_b=conjunto_b,
    )
    _show_static_figure(
        figura,
        f"Unión, intersección y complemento para {titulo_operacion}.",
    )

    col_union, col_interseccion, col_complemento = st.columns(3)
    col_union.metric(
        "Unión",
        "max(μA, μB)",
        help="Grado de pertenencia al menos a uno de los dos conjuntos.",
    )
    col_interseccion.metric(
        "Intersección",
        "min(μA, μB)",
        help="Grado de pertenencia simultánea a ambos conjuntos.",
    )
    col_complemento.metric(
        "Complemento de A",
        "1 − μA",
        help="Grado de pertenencia al conjunto complementario de A.",
    )
    st.write(
        "La **unión** conserva el mayor grado de pertenencia; la "
        "**intersección** conserva el menor; el **complemento** invierte "
        "la membresía respecto de uno. Estas tres operaciones son la base "
        "de la conjunción y la negación que aparecen en las reglas IF-THEN."
    )


def _rule_matrix_dataframe():
    """Construye la matriz Producto × Servicio de las nueve reglas."""
    productos = ("Mala", "Regular", "Excelente")
    servicios = ("Malo", "Regular", "Excelente")
    reglas = {
        (producto, servicio): (numero, propina)
        for numero, (producto, servicio, propina) in enumerate(
            fl.RULES, start=1
        )
    }
    datos = {
        servicio: [
            f"{propina} · R{numero}"
            for numero, propina in (
                reglas[(producto, servicio)] for producto in productos
            )
        ]
        for servicio in servicios
    }
    return pd.DataFrame(
        datos,
        index=pd.Index(productos, name="Producto \\ Servicio"),
    )


def _stripe_rule_matrix(matriz):
    """Aplica filas alternadas a la matriz de reglas."""
    colores = ("#FFFDF9", "#F5EFE6")
    posiciones = {
        etiqueta: posicion
        for posicion, etiqueta in enumerate(matriz.index)
    }

    def _row_style(fila):
        color = colores[posiciones[fila.name] % 2]
        return [
            f"background-color: {color}; color: #2B1B17; "
            "font-weight: 600; text-align: center;"
        ] * len(fila)

    return matriz.style.apply(_row_style, axis=1)


def _rule_option_label(indice):
    """Etiqueta legible de una regla para el selector de U3."""
    producto, servicio, propina = fl.RULES[indice]
    return (
        f"R{indice + 1} · Producto {producto} × Servicio {servicio} "
        f"→ {propina}"
    )


def _render_reglas(df):
    """Sección funcional de la Unidad 3: reglas y relaciones difusas."""
    st.subheader("🔗 Reglas y Relaciones Difusas (U3)")
    st.write(
        "Las 9 reglas IF-THEN combinan Producto y Servicio para determinar "
        "la Propina."
    )

    st.markdown("#### A. Matriz de reglas")
    matriz = _rule_matrix_dataframe()
    st.dataframe(
        _stripe_rule_matrix(matriz),
        width="stretch",
        alt=(
            "Matriz de reglas con la calidad del producto en las filas y la "
            "calidad del servicio en las columnas."
        ),
    )
    st.markdown(
        "**Ejemplo:** Producto **Regular** × Servicio **Excelente** → "
        f"**{matriz.loc['Regular', 'Excelente']}**."
    )
    st.caption(
        "Cada celda indica la propina consecuente y el número de regla. "
        "Las filas representan la calidad del producto y las columnas la "
        "calidad del servicio; las filas alternan color para facilitar la "
        "lectura."
    )

    st.markdown("#### B. Relación difusa de una regla")
    indice = st.selectbox(
        "Regla a visualizar",
        options=list(range(len(fl.RULES))),
        format_func=_rule_option_label,
        key="u3_regla",
    )
    producto, servicio, propina = fl.RULES[indice]
    st.markdown(
        f"**R{indice + 1}:** Si la calidad del producto es **{producto}** "
        f"y la calidad del servicio es **{servicio}**, entonces la propina "
        f"sugerida es **{propina}**."
    )

    figura = fl.plot_fuzzy_relation_heatmap(rule_index=indice)
    col_figura, col_lectura = st.columns([1.35, 1], gap="large")
    with col_figura:
        _show_static_figure(
            figura,
            (
                "Matriz de relación difusa para la regla "
                f"R{indice + 1}: producto {producto} y servicio {servicio}."
            ),
        )

    with col_lectura:
        st.markdown("##### Lectura de R(x, y)")
        st.markdown(
            "- El eje **X** representa la calidad del producto y el eje "
            "**Y** la calidad del servicio.\n"
            "- Cada celda combina las membresías del antecedente con "
            "`min(μProducto(x), μServicio(y))`.\n"
            "- La zona más intensa concentra las combinaciones que activan "
            "mejor la regla; las esquinas se desvanecen.\n"
            "- La matriz describe el antecedente, todavía no la propina."
        )
        st.caption(
            "La implicación de Mamdani usa el mínimo para relacionar los "
            "dos antecedentes. La propina se obtiene hasta componer las "
            "nueve reglas y desdifusificar."
        )

    _render_rule_composition(df)


def _render_rule_composition(df):
    """Compara las composiciones Max-Min y Max-Product del dataset."""
    st.divider()
    st.markdown("#### C. Composición Max-Min vs Max-Product")
    st.write(
        "Las dos composiciones usan las mismas reglas y los mismos "
        "antecedentes; cambia la forma de combinar las membresías. "
        "**Max-Min** conserva la condición más débil y **Max-Product** "
        "multiplica ambas membresías, lo que atenúa la activación cuando "
        "las dos condiciones son moderadas."
    )

    if not isinstance(df, pd.DataFrame) or df.empty:
        st.info(
            "No hay tickets disponibles para comparar los motores.",
            icon=":material/info:",
        )
        return

    columnas = ["Propina_Mamdani", "Propina_MaxProduct"]
    faltantes = [columna for columna in columnas if columna not in df.columns]
    if faltantes:
        st.info(
            "El dataset no contiene las columnas "
            f"`{'`, `'.join(faltantes)}`.",
            icon=":material/info:",
        )
        return

    pares = df[columnas].apply(pd.to_numeric, errors="coerce").dropna()
    if pares.empty or bool((pares == 0).all().all()):
        st.info(
            "Las columnas de propinas todavía están en cero. Ve a "
            "**⚙️ Inferencia (U4)** y usa **🚀 Aplicar a todo el dataset** "
            "para calcularlas.",
            icon=":material/info:",
        )
        return

    mamdani = pares["Propina_Mamdani"]
    maxproduct = pares["Propina_MaxProduct"]
    brecha = (mamdani - maxproduct).abs()
    correlacion = mamdani.corr(maxproduct)
    correlacion_texto = (
        "No definida" if pd.isna(correlacion) else f"{correlacion:.4f}"
    )

    col_mamdani, col_maxproduct, col_brecha, col_correlacion = st.columns(4)
    col_mamdani.metric(
        "Promedio Max-Min",
        f"{mamdani.mean():.2f} %",
        help="Propina media obtenida con la composición Max-Min.",
    )
    col_maxproduct.metric(
        "Promedio Max-Product",
        f"{maxproduct.mean():.2f} %",
        help="Propina media obtenida con la composición multiplicativa.",
    )
    col_brecha.metric(
        "Brecha media",
        f"{brecha.mean():.3f} pp",
        help="Diferencia absoluta promedio entre ambos motores.",
    )
    col_correlacion.metric(
        "Correlación",
        correlacion_texto,
        help="Correlación entre las propinas calculadas por ambos motores.",
    )
    st.caption(
        f"Calculado sobre {len(pares):,} tickets con ambas propinas "
        f"numéricas. La brecha máxima observada es {brecha.max():.3f} pp."
    )
    st.write(
        "Una correlación alta indica que la elección entre Max-Min y "
        "Max-Product no altera de forma importante las decisiones. "
        "**Max-Min** se conserva como motor principal por su lectura "
        "directa; **Max-Product** sirve como contraste de sensibilidad."
    )


def _unpack_sugeno_result(resultado):
    """Normaliza la salida de ``evaluate_tip_sugeno`` a valor y pesos.

    La implementación actual devuelve ``(propina, firing_strengths)``. El
    desempaquetado tolera que en el futuro se devuelva solo el valor.
    """
    if isinstance(resultado, (tuple, list)) and len(resultado) == 2:
        valor, fuerzas = resultado
    else:
        valor, fuerzas = resultado, {}

    try:
        valor = float(valor)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "El motor Sugeno devolvió una propina no numérica."
        ) from exc

    if fuerzas is None:
        fuerzas = {}
    if not isinstance(fuerzas, dict):
        raise ValueError(
            "El motor Sugeno devolvió fuerzas de activación no válidas."
        )

    fuerzas_limpias = {}
    for clave, fuerza in fuerzas.items():
        try:
            fuerzas_limpias[str(clave)] = float(fuerza)
        except (TypeError, ValueError):
            continue
    return valor, fuerzas_limpias


def _firing_strength_table(fuerzas):
    """Construye la tabla de las nueve reglas y sus fuerzas Sugeno."""
    filas = []
    for indice, (producto, servicio, propina) in enumerate(
        fl.RULES, start=1
    ):
        clave = f"R{indice}"
        valor = fuerzas.get(clave, fuerzas.get(indice, 0.0))
        try:
            valor = float(valor)
        except (TypeError, ValueError):
            valor = 0.0
        filas.append(
            {
                "Regla": clave,
                "Producto": producto,
                "Servicio": servicio,
                "Propina": propina,
                "Fuerza": min(max(valor, 0.0), 1.0),
            }
        )
    return pd.DataFrame(filas)


def _evaluate_ticket(producto, servicio):
    """Evalúa un ticket en ambos motores y persiste la comparación."""
    try:
        simulador_mamdani = fl.build_mamdani()
        mamdani = float(
            fl.evaluate_ticket(simulador_mamdani, producto, servicio)
        )
        sugeno, fuerzas = _unpack_sugeno_result(
            fl.evaluate_tip_sugeno(producto, servicio)
        )
        figure = fl.plot_mamdani_vs_sugeno(mamdani, sugeno)
    except Exception as exc:
        st.error(
            f"No fue posible evaluar el ticket: {exc}",
            icon=":material/error:",
        )
        if st.session_state.get("evaluacion") is not None:
            st.caption("Se conserva la última evaluación válida.")
        return

    if figure is None:
        st.error(
            "La comparación no generó una figura.",
            icon=":material/error:",
        )
        return

    _clear_evaluacion()
    st.session_state["evaluacion"] = {
        "producto": float(producto),
        "servicio": float(servicio),
        "mamdani": mamdani,
        "sugeno": float(sugeno),
        "firing": fuerzas,
        "figure": figure,
    }


def _refresh_fcm_tips(df_actualizado):
    """Actualiza las propinas del resultado FCM sin repetir el clustering."""
    result = st.session_state.get("fcm_result")
    if not isinstance(result, dict):
        return

    clustered = result.get("df")
    if not isinstance(clustered, pd.DataFrame):
        _clear_fcm_result()
        return
    if (
        "ID_Ticket" not in clustered.columns
        or "ID_Ticket" not in df_actualizado.columns
    ):
        _clear_fcm_result()
        return

    referencia = (
        df_actualizado.drop_duplicates("ID_Ticket", keep="last")
        .set_index("ID_Ticket")
    )
    if not clustered["ID_Ticket"].isin(referencia.index).all():
        _clear_fcm_result()
        return

    actualizado = clustered.copy()
    for columna in ("Propina_Mamdani", "Propina_MaxProduct"):
        if columna in referencia.columns:
            actualizado[columna] = actualizado["ID_Ticket"].map(
                referencia[columna]
            )

    st.session_state["fcm_result"] = {**result, "df": actualizado}


def _apply_system_to_dataset(df):
    """Calcula las propinas de todo el dataset y lo guarda."""
    if not isinstance(df, pd.DataFrame) or df.empty:
        st.warning(
            "No hay tickets para procesar. Actualiza los datos primero.",
            icon=":material/info:",
        )
        return

    try:
        with st.spinner("Calculando propinas para todos los tickets..."):
            df_actualizado = fl.apply_system_to_dataset(df)
            if not isinstance(df_actualizado, pd.DataFrame):
                raise ValueError("El motor difuso no devolvió un DataFrame.")
            dm.save_data(df_actualizado)
    except Exception as exc:
        st.error(
            f"No fue posible aplicar el sistema al dataset: {exc}",
            icon=":material/error:",
        )
        return

    st.session_state["df"] = df_actualizado
    st.session_state["load_error"] = None
    _clear_reportes()
    _refresh_fcm_tips(df_actualizado)
    _load_tickets.clear()
    st.toast(
        f"Propinas aplicadas y guardadas para {len(df_actualizado):,} tickets.",
        icon=":material/check_circle:",
    )


def _render_evaluacion(evaluacion):
    """Muestra métricas, gráfica y activaciones de una evaluación U4."""
    mamdani = float(evaluacion.get("mamdani", 0.0))
    sugeno = float(evaluacion.get("sugeno", 0.0))
    diferencia = abs(mamdani - sugeno)

    st.markdown(
        "##### Resultado de la evaluación "
        f"(producto = {evaluacion.get('producto', 0.0):.1f}, "
        f"servicio = {evaluacion.get('servicio', 0.0):.1f})"
    )

    col_mamdani, col_sugeno, col_diferencia = st.columns(3)
    col_mamdani.metric(
        "Propina Mamdani",
        f"{mamdani:.2f} %",
        help="Salida del sistema Mamdani con composición Max-Min.",
    )
    col_sugeno.metric(
        "Propina Sugeno",
        f"{sugeno:.2f} %",
        help="Salida del sistema Sugeno (TSK) con consecuentes lineales.",
    )
    col_diferencia.metric(
        "Diferencia",
        f"{diferencia:.2f} pp",
        help="Diferencia absoluta en puntos porcentuales entre ambos motores.",
    )

    if diferencia < 0.005:
        comparacion = (
            "Ambos modelos coinciden prácticamente para esta combinación "
            "de calidades."
        )
    else:
        mayor = "Mamdani" if mamdani > sugeno else "Sugeno"
        comparacion = (
            f"**{mayor}** sugiere una propina {diferencia:.2f} puntos "
            "porcentuales mayor para este ticket."
        )
    st.caption(comparacion)

    col_plot, col_lectura = st.columns([1.25, 1], gap="large")
    with col_plot:
        figure = evaluacion.get("figure")
        if figure is not None:
            st.pyplot(
                figure,
                alt=(
                    "Comparación de propinas: Mamdani "
                    f"{mamdani:.2f} por ciento frente a Sugeno "
                    f"{sugeno:.2f} por ciento."
                ),
            )

    with col_lectura:
        st.markdown("##### Lectura del resultado")
        st.markdown(
            f"- **Mamdani:** {mamdani:.2f} % de propina, obtenido al "
            "desdifusificar el consecuente agregado con el centroide.\n"
            f"- **Sugeno:** {sugeno:.2f} % de propina, calculado como "
            "promedio ponderado de consecuentes lineales.\n"
            f"- **Brecha:** {diferencia:.2f} puntos porcentuales."
        )
        st.caption(
            "Mamdani conserva la interpretabilidad del conjunto difuso de "
            "salida; Sugeno evita la integración numérica y suele ser más "
            "rápido."
        )

    fuerzas = evaluacion.get("firing")
    if isinstance(fuerzas, dict) and fuerzas:
        with st.expander(
            "Fuerzas de activación de las 9 reglas",
            icon=":material/rule:",
        ):
            tabla = _firing_strength_table(fuerzas)
            st.dataframe(
                tabla,
                width="stretch",
                hide_index=True,
                column_config={
                    "Regla": st.column_config.TextColumn("Regla"),
                    "Producto": st.column_config.TextColumn("Producto"),
                    "Servicio": st.column_config.TextColumn("Servicio"),
                    "Propina": st.column_config.TextColumn("Propina"),
                    "Fuerza": st.column_config.ProgressColumn(
                        "Fuerza",
                        min_value=0.0,
                        max_value=1.0,
                        format="%.3f",
                    ),
                },
                alt="Fuerzas de activación de las nueve reglas Sugeno.",
            )
            st.caption(
                "La fuerza de activación es min(μ_producto, μ_servicio). "
                "Una fuerza de 0 indica que la regla no influye en la salida."
            )
    else:
        st.caption(
            "El motor Sugeno no devolvió fuerzas de activación para "
            "esta evaluación."
        )


def _render_inferencia(df):
    """Sección funcional de la Unidad 4: Mamdani frente a Sugeno."""
    st.subheader("⚙️ Inferencia Difusa (U4)")
    st.write(
        "La inferencia combina los grados de pertenencia de la U2 con las "
        "reglas de la U3. **Mamdani** recorta cada consecuente difuso y "
        "desdifusifica el conjunto agregado con el centroide; **Sugeno "
        "(TSK)** usa consecuentes lineales y un promedio ponderado. Aquí se "
        "comparan ambos motores para el mismo ticket."
    )

    col_mamdani, col_sugeno = st.columns(2)
    with col_mamdani:
        st.markdown("#### Mamdani (Max-Min)")
        st.write(
            "Cada regla aporta el mínimo de sus antecedentes. El resultado "
            "es fácil de interpretar porque la salida sigue siendo un "
            "conjunto difuso."
        )
    with col_sugeno:
        st.markdown("#### Sugeno (TSK)")
        st.write(
            "Cada regla aporta una función crisp. La salida es el promedio "
            "ponderado de los consecuentes y no requiere integrar el área."
        )

    st.markdown("#### 1. Evalúa un ticket")
    col_producto, col_servicio = st.columns(2)
    with col_producto:
        producto = st.slider(
            "Calidad_Producto",
            min_value=0.0,
            max_value=10.0,
            value=5.0,
            step=0.1,
            key="u4_producto",
            help="Calidad percibida del producto (0 = mala, 10 = excelente).",
        )
    with col_servicio:
        servicio = st.slider(
            "Calidad_Servicio",
            min_value=0.0,
            max_value=10.0,
            value=5.0,
            step=0.1,
            key="u4_servicio",
            help="Calidad percibida del servicio (0 = mala, 10 = excelente).",
        )

    col_boton, col_ayuda = st.columns([1, 1.7])
    with col_boton:
        evaluar = st.button(
            "🔍 Evaluar Ticket",
            key="u4_evaluar",
            type="primary",
            width="stretch",
        )
    with col_ayuda:
        st.caption(
            "El cálculo se ejecuta en los motores de "
            "`engine/fuzzy_logic.py`. El resultado permanece visible al "
            "cambiar de sección."
        )

    if evaluar:
        _evaluate_ticket(producto, servicio)

    evaluacion = st.session_state.get("evaluacion")
    if isinstance(evaluacion, dict):
        _render_evaluacion(evaluacion)
    else:
        st.info(
            "Ajusta las calidades y presiona **🔍 Evaluar Ticket** para "
            "comparar Mamdani y Sugeno.",
            icon=":material/info:",
        )

    st.divider()
    st.markdown("#### 2. Aplica el sistema a todo el dataset")
    st.write(
        "Calcula `Propina_Mamdani` y `Propina_MaxProduct` para cada ticket, "
        "actualiza la sesión y guarda el resultado en Supabase o en el "
        "respaldo CSV."
    )

    total = len(df) if isinstance(df, pd.DataFrame) else 0
    col_aplicar, col_detalle = st.columns([1, 1.7])
    with col_aplicar:
        aplicar = st.button(
            "🚀 Aplicar a todo el dataset",
            key="u4_aplicar",
            width="stretch",
            disabled=total == 0,
        )
    with col_detalle:
        if total:
            st.caption(
                f"Procesa {total:,} tickets y guarda el resultado con "
                "`dm.save_data`. El esquema actual conserva Mamdani y "
                "Max-Product; Sugeno se usa en la comparación individual."
            )
        else:
            st.caption("No hay tickets disponibles para procesar.")

    if aplicar:
        _apply_system_to_dataset(df)


def _fpc_label(value):
    """Traduce el FPC a una interpretación breve para la interfaz."""
    if value >= 0.7:
        return "partición nítida"
    if value >= 0.5:
        return "partición moderadamente difusa"
    return "partición muy difusa"


def _run_fcm(df, n_clusters, m):
    """Ejecuta FCM, guarda el resultado y cierra la figura anterior."""
    _clear_fcm_result()
    try:
        with st.spinner("Agrupando tickets con Fuzzy C-Means..."):
            figure, clustered, fpc_value = fc.apply_fcm(
                df,
                n_clusters=n_clusters,
                m=m,
            )
    except Exception as exc:
        st.error(
            f"No fue posible ejecutar Fuzzy C-Means: {exc}",
            icon=":material/error:",
        )
        return

    if figure is None:
        st.warning(str(fpc_value), icon=":material/warning:")
        return

    st.session_state["fcm_result"] = {
        "figure": figure,
        "df": clustered,
        "fpc": float(fpc_value),
        "n_clusters": n_clusters,
        "m": m,
    }


def _run_fpc(df):
    """Calcula la curva FPC y guarda la figura en la sesión."""
    _clear_fpc_figure()
    try:
        with st.spinner("Calculando FPC para c = 2 ... 6..."):
            figure = fc.plot_fpc_vs_clusters(df, max_clusters=6)
    except Exception as exc:
        st.error(
            f"No fue posible calcular la curva FPC: {exc}",
            icon=":material/error:",
        )
        return

    st.session_state["fpc_fig"] = figure


def _cluster_column_config():
    """Configura el formato de la tabla de resumen por clúster."""
    return {
        "Cluster_Asignado": st.column_config.NumberColumn(
            "Clúster", format="%d"
        ),
        "Cantidad_Tickets": st.column_config.NumberColumn(
            "Tickets", format="%d"
        ),
        "Promedio_Calidad_Producto": st.column_config.NumberColumn(
            "Producto", format="%.2f"
        ),
        "Promedio_Calidad_Servicio": st.column_config.NumberColumn(
            "Servicio", format="%.2f"
        ),
        "Promedio_Propina_Mamdani": st.column_config.NumberColumn(
            "Propina Mamdani (%)", format="%.2f"
        ),
    }


def _render_clusters(df):
    """Sección funcional de Fuzzy C-Means con controles y resultados."""
    st.subheader("🔮 Unidad 5 · Agrupamiento difuso Fuzzy C-Means")
    st.write(
        "Fuzzy C-Means permite que un ticket pertenezca a varios clústeres "
        "con distintos grados de pertenencia. A diferencia de K-Means, no "
        "impone fronteras rígidas. El coeficiente de partición difusa (FPC) "
        "resume qué tan nítida es la partición: los valores cercanos a 1 "
        "indican grupos bien separados."
    )
    st.markdown(
        "**Variables de entrada:** `Calidad_Producto` y `Calidad_Servicio`, "
        "ambas en el universo **[0, 10]**."
    )

    if not isinstance(df, pd.DataFrame) or df.empty:
        st.warning(
            "No hay tickets para agrupar. Actualiza los datos desde la barra "
            "lateral e inténtalo de nuevo.",
            icon=":material/database_off:",
        )
        return

    st.markdown("#### Parámetros del agrupamiento")
    col_clusters, col_m = st.columns(2)
    with col_clusters:
        n_clusters = st.slider(
            "Número de clústeres (c)",
            min_value=2,
            max_value=6,
            value=3,
            step=1,
            key="u5_n_clusters",
        )
    with col_m:
        m = st.number_input(
            "Exponente de difusificación (m)",
            min_value=1.1,
            max_value=4.0,
            value=2.0,
            step=0.1,
            format="%.1f",
            key="u5_m",
        )
    st.caption(
        "Un valor de m cercano a 1 produce pertenencias casi rígidas; al "
        "aumentarlo, los clústeres se vuelven más difusos."
    )

    col_run, col_curve = st.columns([1.25, 1])
    with col_run:
        ejecutar_fcm = st.button(
            "Ejecutar Fuzzy C-Means",
            key="u5_run_fcm",
            type="primary",
            width="stretch",
            icon=":material/scatter_plot:",
        )
    with col_curve:
        ejecutar_fpc = st.button(
            "Ver FPC vs. clústeres",
            key="u5_run_fpc",
            width="stretch",
            icon=":material/show_chart:",
        )

    if ejecutar_fcm:
        _run_fcm(df, n_clusters, float(m))
    if ejecutar_fpc:
        _run_fpc(df)

    result = st.session_state.get("fcm_result")
    if result:
        fpc_value = float(result["fpc"])
        st.markdown(
            f"#### Resultados para c = {result['n_clusters']} y "
            f"m = {result['m']:g}"
        )

        metrica_fpc, metrica_tickets, metrica_clusters = st.columns(3)
        metrica_fpc.metric(
            "Coeficiente de partición difusa (FPC)",
            f"{fpc_value:.3f}",
            help=(
                "Valores cercanos a 1 indican una partición más nítida; "
                "valores cercanos a 0 indican pertenencias muy compartidas."
            ),
        )
        metrica_tickets.metric(
            "Tickets agrupados",
            f"{len(result['df']):,}",
        )
        metrica_clusters.metric("Clústeres", str(result["n_clusters"]))
        st.caption(
            f"FPC = {fpc_value:.3f}: {_fpc_label(fpc_value)}. "
            "La curva FPC permite comparar esta solución con otros valores "
            "de c."
        )

        col_plot, col_summary = st.columns([1.45, 1], gap="large")
        with col_plot:
            st.pyplot(
                result["figure"],
                alt=(
                    "Dispersión de tickets según calidad del producto y del "
                    "servicio, con los centroides de cada clúster"
                ),
            )
        with col_summary:
            st.markdown("##### Resumen por clúster")
            try:
                resumen = fc.get_cluster_summary(result["df"])
            except Exception as exc:
                st.error(
                    f"No fue posible resumir los clústeres: {exc}",
                    icon=":material/error:",
                )
            else:
                st.dataframe(
                    resumen,
                    width="stretch",
                    hide_index=True,
                    column_config=_cluster_column_config(),
                    alt="Resumen de tickets y promedios por clúster",
                )
                if "Promedio_Propina_Mamdani" in resumen.columns:
                    propinas = pd.to_numeric(
                        resumen["Promedio_Propina_Mamdani"],
                        errors="coerce",
                    ).fillna(0.0)
                    if propinas.abs().max() < 1e-12:
                        st.caption(
                            "La propina Mamdani aún está en 0; se calculará "
                            "al ejecutar la inferencia (U4)."
                        )

        with st.expander(
            "Ver tickets con su clúster asignado",
            icon=":material/table_view:",
        ):
            st.dataframe(
                result["df"].head(100),
                width="stretch",
                hide_index=True,
                alt="Primeros cien tickets con su clúster asignado",
            )
            st.caption(
                f"Se muestran 100 de {len(result['df']):,} tickets; la "
                "columna `Cluster_Asignado` contiene el clúster dominante."
            )
    else:
        st.caption(
            "Ajusta los parámetros y presiona «Ejecutar Fuzzy C-Means» para "
            "ver la gráfica, el FPC y el resumen por clúster."
        )

    fpc_figure = st.session_state.get("fpc_fig")
    if fpc_figure is not None:
        with st.expander(
            "Curva FPC vs. número de clústeres",
            expanded=True,
        ):
            st.pyplot(
                fpc_figure,
                alt=(
                    "Curva del coeficiente de partición difusa para "
                    "diferentes números de clústeres"
                ),
            )
            st.caption(
                "El punto dorado marca el número de clústeres con el FPC "
                "más alto. Un FPC alto no garantiza grupos útiles por sí "
                "solo: también conviene revisar la interpretación de los "
                "centroides."
            )


def _generar_documento(tipo, df):
    """Genera un reporte o presentación y guarda los bytes en la sesión."""
    # Importación diferida: la app no paga el costo de ReportLab ni pptx
    # hasta que la persona entra a la sección de reportes.
    from engine import didactic_report as dr
    from engine import pptx_generator as pg
    from engine import report_generator as rg
    from engine import seminario_pptx_generator as spg
    from engine import seminario_report as sr

    configuracion = {
        "reporte_pdf": {
            "funcion": rg.generate_thesis_pdf,
            "mensaje": "Componiendo el reporte académico de 25 páginas...",
            "destino": "reporte_pdf_bytes",
            "exito": "Reporte PDF generado correctamente.",
        },
        "reporte_seminario": {
            "funcion": sr.generate_seminario_pdf,
            "mensaje": "Componiendo el Reporte Final de Seminario I...",
            "destino": "reporte_seminario_bytes",
            "exito": "Reporte de Seminario I generado correctamente.",
        },
        "reporte_didactico": {
            "funcion": dr.generate_didactic_pdf,
            "mensaje": "Preparando el reporte didáctico para la cafetería...",
            "destino": "reporte_didactico_bytes",
            "exito": "Reporte didáctico generado correctamente.",
        },
        "presentacion_pptx": {
            "funcion": pg.generate_presentation,
            "mensaje": "Componiendo las 18 diapositivas de la presentación...",
            "destino": "presentacion_pptx_bytes",
            "exito": "Presentación PPTX generada correctamente.",
        },
        "presentacion_pdf": {
            "funcion": pg.generate_presentation_pdf,
            "mensaje": "Componiendo la versión PDF de las diapositivas...",
            "destino": "presentacion_pdf_bytes",
            "exito": "Presentación PDF generada correctamente.",
        },
        "presentacion_seminario": {
            "funcion": spg.generate_seminario_presentation,
            "mensaje": "Componiendo las 22 diapositivas del Seminario I...",
            "destino": "presentacion_seminario_bytes",
            "exito": "Presentación del Seminario I generada correctamente.",
        },
    }
    opcion = configuracion[tipo]
    try:
        with st.spinner(opcion["mensaje"]):
            data = opcion["funcion"](df)
    except Exception as exc:
        st.error(
            f"No fue posible generar el documento: {exc}",
            icon=":material/error:",
        )
        return

    st.session_state[opcion["destino"]] = data
    st.toast(opcion["exito"], icon=":material/check_circle:")


def _render_reportes(df):
    """Sección de descarga del reporte y de la presentación."""
    st.subheader("📄 Reportes y presentación")
    has_data = isinstance(df, pd.DataFrame) and not df.empty
    total = len(df) if has_data else 0
    st.caption(
        f"📦 Los documentos se generan a partir de **{total:,}** tickets "
        "cargados en la sesión."
    )
    st.write(
        "Descarga el reporte académico de 25 páginas, el Reporte Final de "
        "Seminario I, la presentación de 18 diapositivas, su versión PDF o "
        "el reporte didáctico para dueños de cafetería. La generación usa "
        "una copia de los datos: no modifica Supabase ni el respaldo local."
    )

    with st.container(key="reportes_grid"):
        col_pdf, col_pptx, col_slides = st.columns(3, gap="large")

        with col_pdf:
            with st.container(border=True):
                st.markdown("#### ☕ Reporte académico")
                st.caption(
                    "25 páginas con portada, índice, cinco unidades, "
                    "resultados, anexos y referencias."
                )
                if st.button(
                    "📄 Generar Reporte PDF",
                    key="reporte_pdf_generar",
                    type="primary",
                    width="stretch",
                    disabled=not has_data,
                ):
                    _generar_documento("reporte_pdf", df)
                pdf_bytes = st.session_state.get("reporte_pdf_bytes")
                st.download_button(
                    "⬇️ Descargar reporte PDF",
                    data=pdf_bytes or b"",
                    file_name="SisDifusos_Reporte_Academico.pdf",
                    mime="application/pdf",
                    key="reporte_pdf_descargar",
                    width="stretch",
                    disabled=not bool(pdf_bytes),
                )
                if pdf_bytes:
                    st.caption(
                        f"Listo · {len(pdf_bytes) / (1024 * 1024):.2f} MB"
                    )

        with col_pptx:
            with st.container(border=True):
                st.markdown("#### 📊 Presentación PowerPoint")
                st.caption(
                    "18 diapositivas con diseño de menú de cafetería, "
                    "gráficas y tablas."
                )
                if st.button(
                    "📊 Generar Presentación PPTX",
                    key="presentacion_pptx_generar",
                    type="primary",
                    width="stretch",
                    disabled=not has_data,
                ):
                    _generar_documento("presentacion_pptx", df)
                pptx_bytes = st.session_state.get(
                    "presentacion_pptx_bytes"
                )
                st.download_button(
                    "⬇️ Descargar presentación PPTX",
                    data=pptx_bytes or b"",
                    file_name="SisDifusos_Presentacion.pptx",
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "presentationml.presentation"
                    ),
                    key="presentacion_pptx_descargar",
                    width="stretch",
                    disabled=not bool(pptx_bytes),
                )
                if pptx_bytes:
                    st.caption(
                        f"Listo · {len(pptx_bytes) / (1024 * 1024):.2f} MB"
                    )

        with col_slides:
            with st.container(border=True):
                st.markdown("#### 📄 Presentación en PDF")
                st.caption(
                    "La misma presentación en formato PDF, lista para "
                    "proyectar o imprimir."
                )
                if st.button(
                    "📊 Generar Presentación PDF",
                    key="presentacion_pdf_generar",
                    type="primary",
                    width="stretch",
                    disabled=not has_data,
                ):
                    _generar_documento("presentacion_pdf", df)
                slides_bytes = st.session_state.get(
                    "presentacion_pdf_bytes"
                )
                st.download_button(
                    "⬇️ Descargar presentación PDF",
                    data=slides_bytes or b"",
                    file_name="SisDifusos_Presentacion.pdf",
                    mime="application/pdf",
                    key="presentacion_pdf_descargar",
                    width="stretch",
                    disabled=not bool(slides_bytes),
                )
                if slides_bytes:
                    st.caption(
                        f"Listo · {len(slides_bytes) / (1024 * 1024):.2f} MB"
                    )

    with st.container(border=True):
        col_texto, col_accion = st.columns([1.7, 1], gap="large")

        with col_texto:
            st.markdown("#### 🎓 Reporte de Análisis (Didáctico)")
            st.caption(
                "16 páginas en lenguaje de negocio, pensadas para dueños y "
                "gerentes de cafetería."
            )
            st.markdown(
                "- Explica cada gráfica y qué decisión permite tomar.\n"
                "- Incluye fichas de membresías, reglas, Mamdani vs. Sugeno, "
                "clústeres FCM y curva FPC.\n"
                "- Cierra con un plan de acción priorizado y un checklist de "
                "30 días."
            )

        with col_accion:
            if st.button(
                "🎓 Generar Reporte de Análisis (Didáctico)",
                key="reporte_didactico_generar",
                type="primary",
                width="stretch",
                disabled=not has_data,
            ):
                _generar_documento("reporte_didactico", df)
            didactico_bytes = st.session_state.get("reporte_didactico_bytes")
            st.download_button(
                "⬇️ Descargar reporte didáctico",
                data=didactico_bytes or b"",
                file_name="Reporte_Analisis_Propinas.pdf",
                mime="application/pdf",
                key="reporte_didactico_descargar",
                width="stretch",
                disabled=not bool(didactico_bytes),
            )
            if didactico_bytes:
                st.caption(f"Listo · {len(didactico_bytes) / 1024:.0f} KB")

    with st.container(border=True):
        col_texto, col_accion = st.columns([1.7, 1], gap="large")

        with col_texto:
            st.markdown("#### 🎓 Reporte Final · Seminario I")
            st.caption(
                "Documento académico de posgrado con portada institucional, "
                "índice, trece secciones y anexo de glosario."
            )
            st.markdown(
                "- Cubre conjuntos y relaciones difusas, Mamdani Max-Min y "
                "Max-Product, Sugeno TSK y Fuzzy C-Means.\n"
                "- Incluye tablas de reglas, escenarios, comparativo de "
                "motores, FPC y muestra de tickets.\n"
                "- Cierra con conclusiones, recomendaciones y referencias APA."
            )

        with col_accion:
            if st.button(
                "🎓 Generar Reporte Final Seminario I",
                key="reporte_seminario_generar",
                type="primary",
                width="stretch",
                disabled=not has_data,
            ):
                _generar_documento("reporte_seminario", df)
            seminario_bytes = st.session_state.get("reporte_seminario_bytes")
            st.download_button(
                "⬇️ Descargar reporte de Seminario I",
                data=seminario_bytes or b"",
                file_name="SisDifusos_Reporte_Seminario_I.pdf",
                mime="application/pdf",
                key="reporte_seminario_descargar",
                width="stretch",
                disabled=not bool(seminario_bytes),
            )
            if seminario_bytes:
                st.caption(
                    f"Listo · {len(seminario_bytes) / (1024 * 1024):.2f} MB"
                )

    with st.container(border=True):
        col_texto, col_accion = st.columns([1.7, 1], gap="large")

        with col_texto:
            st.markdown("#### 🖥️ Presentación · Seminario I")
            st.caption(
                "22 diapositivas que exponen el Reporte Final de Seminario I "
                "con ocho figuras generadas en vivo."
            )
            st.markdown(
                "- Recorre objetivos, justificación, metas SMART y metodología "
                "en el mismo lenguaje visual de cafetería.\n"
                "- Integra figuras de membresías, operaciones difusas, relación, "
                "superficie Mamdani, Mamdani vs. Sugeno, FCM y FPC.\n"
                "- Incluye tablas de metas, variables, reglas y validación, más "
                "análisis, discusión y conclusiones con cifras del lote."
            )

        with col_accion:
            if st.button(
                "🖥️ Generar Presentación Seminario I (PPTX)",
                key="presentacion_seminario_generar",
                type="primary",
                width="stretch",
                disabled=not has_data,
            ):
                _generar_documento("presentacion_seminario", df)
            seminario_pptx_bytes = st.session_state.get(
                "presentacion_seminario_bytes"
            )
            st.download_button(
                "⬇️ Descargar presentación del Seminario I",
                data=seminario_pptx_bytes or b"",
                file_name="SisDifusos_Presentacion_Seminario_I.pptx",
                mime=(
                    "application/vnd.openxmlformats-officedocument."
                    "presentationml.presentation"
                ),
                key="presentacion_seminario_descargar",
                width="stretch",
                disabled=not bool(seminario_pptx_bytes),
            )
            if seminario_pptx_bytes:
                st.caption(
                    f"Listo · {len(seminario_pptx_bytes) / 1024:.0f} KB"
                )

    st.info(
        "La primera generación puede tardar unos segundos porque recalcula "
        "Mamdani, Sugeno y Fuzzy C-Means si las columnas de inferencia "
        "están vacías. Los archivos quedan disponibles hasta que cambies "
        "los datos o recargues la página.",
        icon=":material/info:",
    )


def _render_footer():
    """Pie de página institucional de la aplicación."""
    st.markdown(
        '<div class="sd-footer">'
        "SisDifusos · Sistemas Difusos Inteligentes · "
        "TecNM Virtual / Maestría en Inteligencia Artificial<br/>"
        f"{PROJECT_AUTHOR} · {PROJECT_EMAIL}"
        "</div>",
        unsafe_allow_html=True,
    )


def main():
    """Orquesta la navegación, la carga de datos y el contenido por sección."""
    _init_state()
    _inject_styles()
    _render_nav()

    flash = st.session_state.pop("flash", None)
    if flash:
        st.toast(flash, icon=":material/check_circle:")

    df, load_error = _ensure_data()
    _render_sidebar(df)

    if not isinstance(df, pd.DataFrame):
        st.error(
            "El estado de la sesión no contiene un DataFrame válido.",
            icon=":material/error:",
        )
        if load_error:
            st.caption(f"Detalle de la carga: {load_error}")
        st.stop()

    if load_error:
        st.error(
            f"No fue posible cargar el dataset: {load_error}",
            icon=":material/cloud_off:",
        )
    elif df.empty:
        st.warning(
            "El dataset está vacío. Actualiza los datos desde la barra "
            "lateral para comenzar.",
            icon=":material/info:",
        )

    active = st.session_state.get("active_tab", "inicio")
    if active not in NAV_IDS:
        active = "inicio"

    with st.container(key=f"tab_content_{active}"):
        if active == "datos":
            _render_datos(df)
        elif active == "conjuntos":
            _render_conjuntos()
        elif active == "reglas":
            _render_reglas(df)
        elif active == "inferencia":
            _render_inferencia(df)
        elif active == "clusters":
            _render_clusters(df)
        elif active == "reportes":
            _render_reportes(df)
        else:
            _render_inicio(df)

    _render_footer()


main()

