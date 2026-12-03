"""Generación del reporte académico en PDF de SisDifusos.

El documento sigue la paleta de la cafetería (espresso, crema, matcha y
latte) y reutiliza los motores difusos de :mod:`engine.fuzzy_logic` y
:mod:`engine.fuzzy_clustering`. La función pública principal es
``generate_thesis_pdf``; las utilidades de preparación y las gráficas se
comparten con :mod:`engine.pptx_generator` para mantener coherencia visual.
"""

from __future__ import annotations

import io
import os
from datetime import date

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401  (registra proyección 3D)
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

from . import data_manager as dm
from . import fuzzy_clustering as fc
from . import fuzzy_logic as fl

# --------------------------------------------------------------------------- #
# Paleta y geometría
# --------------------------------------------------------------------------- #
ESPRESSO = colors.HexColor("#3E2723")
ESPRESSO_SOFT = colors.HexColor("#5D4037")
CREAM = colors.HexColor("#FDFBF7")
CREAM_DEEP = colors.HexColor("#F5EFE6")
LATTE = colors.HexColor("#D4A373")
LATTE_SOFT = colors.HexColor("#EAD8C2")
LATTE_PALE = colors.HexColor("#F3E6D6")
MATCHA = colors.HexColor("#4CAF50")
MATCHA_DARK = colors.HexColor("#2E7D32")
INK = colors.HexColor("#2B1B17")
MUTED = colors.HexColor("#7A6258")
WHITE = colors.HexColor("#FFFFFF")
TABLE_ALT = colors.HexColor("#FFFDF9")

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN_X = 2.0 * cm
MARGIN_TOP = 2.0 * cm
MARGIN_BOTTOM = 1.85 * cm
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN_X
CONTENT_HEIGHT = PAGE_HEIGHT - MARGIN_TOP - MARGIN_BOTTOM

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
LOGO_TECNM = os.path.join(ASSETS_DIR, "logo_tecnm_virtual.png")
LOGO_MAESTRIA = os.path.join(ASSETS_DIR, "logo_maestria_ia.png")

AUTHOR = "Lic. Raygoza Flores Gabriel"
EMAIL = "lm26210061@tectijuana.edu.mx"
SUBJECT = "Sistemas Difusos Inteligentes"
PROFESSOR = "Dr. Oscar Castillo López"
INSTITUTION = "TecNM Virtual · Maestría en Inteligencia Artificial"

PALETTE = {
    "espresso": "#3E2723",
    "espresso_soft": "#5D4037",
    "cream": "#FDFBF7",
    "cream_deep": "#F5EFE6",
    "latte": "#D4A373",
    "latte_soft": "#EAD8C2",
    "matcha": "#4CAF50",
    "matcha_dark": "#2E7D32",
    "ink": "#2B1B17",
    "muted": "#7A6258",
}

CAFE_CMAP = LinearSegmentedColormap.from_list(
    "sd_cafe",
    ["#FDFBF7", "#EAD8C2", "#D4A373", "#8D6E63", "#3E2723"],
)

# --------------------------------------------------------------------------- #
# Fuentes y estilos
# --------------------------------------------------------------------------- #
def _font_path(filename: str) -> str:
    """Devuelve la ruta de una fuente incluida con Matplotlib."""
    return os.path.join(matplotlib.get_data_path(), "fonts", "ttf", filename)


def _register_fonts() -> tuple[str, str, str]:
    """Registra DejaVu Sans para conservar tildes y el glifo del café."""
    registered = set(pdfmetrics.getRegisteredFontNames())
    family = (
        ("SDSans", "DejaVuSans.ttf"),
        ("SDSans-Bold", "DejaVuSans-Bold.ttf"),
        ("SDSans-Oblique", "DejaVuSans-Oblique.ttf"),
    )
    for name, filename in family:
        if name not in registered:
            pdfmetrics.registerFont(TTFont(name, _font_path(filename)))
    return "SDSans", "SDSans-Bold", "SDSans-Oblique"


FONT, FONT_BOLD, FONT_ITALIC = _register_fonts()


def _build_styles() -> dict[str, ParagraphStyle]:
    """Construye los estilos tipográficos del reporte."""
    base = getSampleStyleSheet()
    return {
        "cover_kicker": ParagraphStyle(
            "SDCoverKicker",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=9,
            leading=13,
            textColor=LATTE,
            alignment=TA_CENTER,
            spaceAfter=14,
        ),
        "cover_title": ParagraphStyle(
            "SDCoverTitle",
            parent=base["Title"],
            fontName=FONT_BOLD,
            fontSize=31,
            leading=37,
            textColor=ESPRESSO,
            alignment=TA_CENTER,
            spaceAfter=4,
        ),
        "cover_subtitle": ParagraphStyle(
            "SDCoverSubtitle",
            parent=base["Normal"],
            fontName=FONT_ITALIC,
            fontSize=15,
            leading=21,
            textColor=ESPRESSO_SOFT,
            alignment=TA_CENTER,
            spaceAfter=16,
        ),
        "cover_meta": ParagraphStyle(
            "SDCoverMeta",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=9.5,
            leading=15,
            textColor=INK,
            alignment=TA_CENTER,
        ),
        "cover_author": ParagraphStyle(
            "SDCoverAuthor",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=11,
            leading=15,
            textColor=ESPRESSO,
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "h1": ParagraphStyle(
            "SDHeading1",
            parent=base["Heading1"],
            fontName=FONT_BOLD,
            fontSize=20,
            leading=25,
            textColor=ESPRESSO,
            spaceBefore=0,
            spaceAfter=10,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "SDHeading2",
            parent=base["Heading2"],
            fontName=FONT_BOLD,
            fontSize=12.5,
            leading=16,
            textColor=ESPRESSO_SOFT,
            spaceBefore=7,
            spaceAfter=5,
            keepWithNext=True,
        ),
        "h3": ParagraphStyle(
            "SDHeading3",
            parent=base["Heading3"],
            fontName=FONT_BOLD,
            fontSize=10.5,
            leading=14,
            textColor=ESPRESSO,
            spaceBefore=5,
            spaceAfter=3,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "SDBody",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=9.4,
            leading=14.2,
            textColor=INK,
            alignment=TA_JUSTIFY,
            spaceAfter=6,
        ),
        "body_left": ParagraphStyle(
            "SDBodyLeft",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=9.4,
            leading=14.2,
            textColor=INK,
            alignment=TA_LEFT,
            spaceAfter=6,
        ),
        "small": ParagraphStyle(
            "SDSmall",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=8.1,
            leading=11.5,
            textColor=MUTED,
            alignment=TA_LEFT,
        ),
        "caption": ParagraphStyle(
            "SDCaption",
            parent=base["Normal"],
            fontName=FONT_ITALIC,
            fontSize=7.7,
            leading=10.5,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceBefore=3,
            spaceAfter=7,
        ),
        "table_caption": ParagraphStyle(
            "SDTableCaption",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=8.5,
            leading=11.4,
            textColor=ESPRESSO_SOFT,
            alignment=TA_LEFT,
            spaceBefore=6,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "table_header": ParagraphStyle(
            "SDTableHeader",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=7.9,
            leading=10,
            textColor=CREAM,
            alignment=TA_LEFT,
        ),
        "table_cell": ParagraphStyle(
            "SDTableCell",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=7.8,
            leading=10.2,
            textColor=INK,
            alignment=TA_LEFT,
        ),
        "table_cell_center": ParagraphStyle(
            "SDTableCellCenter",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=7.8,
            leading=10.2,
            textColor=INK,
            alignment=TA_CENTER,
        ),
        "callout_title": ParagraphStyle(
            "SDCalloutTitle",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=9.2,
            leading=12,
            textColor=ESPRESSO,
            spaceAfter=3,
        ),
        "callout_body": ParagraphStyle(
            "SDCalloutBody",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=8.5,
            leading=12.2,
            textColor=INK,
            alignment=TA_JUSTIFY,
        ),
        "toc1": ParagraphStyle(
            "SDTOC1",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=9.4,
            leading=16,
            textColor=ESPRESSO,
            leftIndent=0,
            firstLineIndent=0,
            spaceBefore=2,
        ),
        "toc2": ParagraphStyle(
            "SDTOC2",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=8.3,
            leading=12.5,
            textColor=ESPRESSO_SOFT,
            leftIndent=18,
            firstLineIndent=0,
        ),
        "metric_value": ParagraphStyle(
            "SDMetricValue",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=17,
            leading=20,
            textColor=ESPRESSO,
            alignment=TA_CENTER,
        ),
        "metric_label": ParagraphStyle(
            "SDMetricLabel",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=7.3,
            leading=9.5,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
    }


STYLES = _build_styles()


# --------------------------------------------------------------------------- #
# Preparación de datos y métricas
# --------------------------------------------------------------------------- #
def _prepare_dataframe(df) -> pd.DataFrame:
    """Normaliza el dataset y garantiza las columnas de inferencia.

    Acepta los nombres de la app o los nombres de Supabase, recorta las
    calidades al universo [0, 10], reconstruye la propina real cuando falta y
    ejecuta Mamdani, Max-Product y Sugeno solo si las columnas no contienen
    resultados válidos.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Se esperaba un pandas.DataFrame con tickets.")

    aliases = {
        "id_ticket": "ID_Ticket",
        "calidad_producto": "Calidad_Producto",
        "calidad_servicio": "Calidad_Servicio",
        "propina_mamdani": "Propina_Mamdani",
        "propina_maxproduct": "Propina_MaxProduct",
        "propina_sugeno": "Propina_Sugeno",
        "propina_real_simulada": "Propina_Real_Simulada",
    }
    prepared = df.rename(columns=aliases).copy()
    target_columns = list(dm.COLUMNS)
    if "Propina_Sugeno" in prepared.columns:
        target_columns.append("Propina_Sugeno")
    prepared = prepared.reindex(columns=target_columns).reset_index(drop=True)

    for column in dm.NUMERIC_COLUMNS:
        prepared[column] = pd.to_numeric(
            prepared[column], errors="coerce"
        )

    for column in ("Calidad_Producto", "Calidad_Servicio"):
        prepared[column] = prepared[column].clip(0.0, 10.0)

    valid = prepared[["Calidad_Producto", "Calidad_Servicio"]].notna().all(
        axis=1
    )
    prepared = prepared.loc[valid].reset_index(drop=True)
    if prepared.empty:
        raise ValueError(
            "El dataset no contiene tickets con calidades numéricas válidas."
        )

    faltante_real = prepared["Propina_Real_Simulada"].isna()
    prepared.loc[faltante_real, "Propina_Real_Simulada"] = (
        (
            prepared.loc[faltante_real, "Calidad_Producto"]
            + prepared.loc[faltante_real, "Calidad_Servicio"]
        )
        / 2.0
        * dm.FACTOR_PROPINA
    ).round(2)

    inference_columns = (
        "Propina_Mamdani",
        "Propina_MaxProduct",
        "Propina_Sugeno",
    )
    needs_inference = any(
        column not in prepared.columns
        or prepared[column].isna().all()
        or float(pd.to_numeric(prepared[column], errors="coerce").abs().max())
        < 1e-12
        for column in inference_columns
    )
    if needs_inference:
        prepared = fl.apply_system_to_dataset(prepared, include_sugeno=True)

    for column in inference_columns:
        prepared[column] = pd.to_numeric(
            prepared[column], errors="coerce"
        ).fillna(0.0)

    prepared["ID_Ticket"] = (
        prepared["ID_Ticket"].fillna("").astype(str).str.strip()
    )
    return prepared.reset_index(drop=True)


def _safe_mean(series) -> float:
    """Promedio numérico que devuelve 0.0 ante series vacías."""
    values = pd.to_numeric(series, errors="coerce").dropna()
    return float(values.mean()) if not values.empty else 0.0


def _safe_std(series) -> float:
    """Desviación estándar numérica que devuelve 0.0 si no aplica."""
    values = pd.to_numeric(series, errors="coerce").dropna()
    return float(values.std(ddof=0)) if not values.empty else 0.0


def _safe_corr(left, right) -> float:
    """Correlación de Pearson protegida contra varianza cero."""
    first = pd.to_numeric(left, errors="coerce")
    second = pd.to_numeric(right, errors="coerce")
    valid = first.notna() & second.notna()
    if valid.sum() < 2 or first[valid].nunique() < 2 or second[valid].nunique() < 2:
        return 0.0
    return float(first[valid].corr(second[valid]))


def _metrics(df: pd.DataFrame) -> dict:
    """Resume el dataset para las tablas y los indicadores del reporte."""
    n = len(df)
    real = df["Propina_Real_Simulada"]
    mamdani = df["Propina_Mamdani"]
    maxproduct = df["Propina_MaxProduct"]
    sugeno = df["Propina_Sugeno"]
    return {
        "n": n,
        "producto": _safe_mean(df["Calidad_Producto"]),
        "servicio": _safe_mean(df["Calidad_Servicio"]),
        "real": _safe_mean(real),
        "mamdani": _safe_mean(mamdani),
        "maxproduct": _safe_mean(maxproduct),
        "sugeno": _safe_mean(sugeno),
        "std_mamdani": _safe_std(mamdani),
        "std_sugeno": _safe_std(sugeno),
        "mae_mamdani": float(
            (mamdani - real).abs().mean()
        ) if n else 0.0,
        "mae_maxproduct": float(
            (maxproduct - real).abs().mean()
        ) if n else 0.0,
        "mae_sugeno": float(
            (sugeno - real).abs().mean()
        ) if n else 0.0,
        "corr_mamdani": _safe_corr(mamdani, real),
        "corr_sugeno": _safe_corr(sugeno, real),
        "max_mamdani": float(mamdani.max()) if n else 0.0,
        "min_mamdani": float(mamdani.min()) if n else 0.0,
        "altas": int((mamdani >= 15.0).sum()),
        "bajas": int((mamdani <= 10.0).sum()),
        "generado": date.today().strftime("%d/%m/%Y"),
    }


# Interpretación lingüística, ejemplo numérico y justificación de cada regla.
# El ejemplo alimenta la tabla de fuerzas de activación de la Unidad 3.
RULE_GUIDE = (
    (
        "R1",
        "Cliente insatisfecho con todo",
        2.0,
        1.5,
        "representa el escenario más desfavorable. El cliente evalúa el café "
        "y la atención por debajo de lo esperado, de modo que ninguna "
        "dimensión compensa a la otra y la propina se mantiene en el mínimo.",
    ),
    (
        "R2",
        "Producto malo, servicio aceptable",
        2.0,
        4.2,
        "mantiene el problema en el producto, pero reconoce una atención apenas "
        "aceptable. La conjunción toma la condición más débil, así que la "
        "fuerza queda por debajo de 1 y la propina sigue en Baja: un servicio "
        "correcto no rescata un mal café.",
    ),
    (
        "R3",
        "Servicio compensa el producto",
        2.0,
        9.0,
        "introduce la primera compensación de la base. La atención excelente "
        "eleva la propina a Media aunque el producto sea malo: se reconoce el "
        "esfuerzo del personal sin llegar a Alta, porque el cliente sigue "
        "insatisfecho con lo que consumió.",
    ),
    (
        "R4",
        "Servicio malo, producto aceptable",
        4.5,
        1.5,
        "es el espejo de R2 con las dimensiones invertidas: el producto es "
        "aceptable y la atención es la que falla. Un producto correcto no "
        "mejora la propina cuando el servicio es malo, porque el trato es la "
        "dimensión que el cliente percibe de forma directa.",
    ),
    (
        "R5",
        "Experiencia promedio",
        5.0,
        5.0,
        "funciona como punto neutro de la base. Ambas entradas se evalúan "
        "como aceptables y la propina queda en el centro del universo; su "
        "región de influencia es la más estrecha del espacio de entrada, "
        "porque exige que producto y servicio se sitúen alrededor de 5 al "
        "mismo tiempo.",
    ),
    (
        "R6",
        "Servicio excelente compensa",
        5.5,
        9.0,
        "deja que la atención domine la decisión. Un producto solo regular, "
        "con membresía parcial, alcanza propina Alta cuando el servicio es "
        "excelente, lo que refleja una convención de servicio: el trato "
        "recibido pesa mucho en la decisión de dejar propina.",
    ),
    (
        "R7",
        "Producto excelente compensa servicio",
        9.0,
        1.5,
        "es el caso asimétrico más discutido de la base. Un producto "
        "excepcional con atención deficiente produce propina Media y no "
        "Alta, porque una sola dimensión sobresaliente no debe borrar una "
        "mala experiencia de servicio; su calibración con el personal es una "
        "de las recomendaciones del reporte.",
    ),
    (
        "R8",
        "Producto excelente domina",
        9.0,
        5.5,
        "confirma que el producto excelente domina cuando la atención no es "
        "deficiente. La propina sube a Alta porque el cliente valora "
        "principalmente lo que consumió y no hay un servicio malo que lo "
        "contrapese.",
    ),
    (
        "R9",
        "Cliente totalmente satisfecho",
        9.0,
        9.5,
        "describe el mejor escenario. Ambas dimensiones se evalúan como "
        "excelentes, la regla es la única activa y la propina alcanza el "
        "valor más alto que entrega el motor.",
    ),
)


def _rules_dataframe() -> pd.DataFrame:
    """Devuelve las nueve reglas en un DataFrame listo para tablas."""
    rows = []
    for index, ((producto, servicio, propina), guide) in enumerate(
        zip(fl.RULES, RULE_GUIDE), start=1
    ):
        rows.append(
            {
                "Regla": f"R{index}",
                "Producto": producto,
                "Servicio": servicio,
                "Propina": propina,
                "Lectura": (
                    f"Si producto es {producto.lower()} y servicio es "
                    f"{servicio.lower()}, entonces propina {propina.lower()}."
                ),
                "Interpretación": guide[1],
            }
        )
    return pd.DataFrame(rows)


def _membership_degree(variable: str, label: str, value: float) -> float:
    """Calcula μ(x) de una etiqueta de entrada en un valor concreto."""
    mfs = fl.PRODUCTO_MFS if variable == "producto" else fl.SERVICIO_MFS
    mf_type, params = mfs[label]
    universe = np.array([float(value)])
    return float(fl._membership_values(universe, mf_type, params)[0])


def _rule_dominance(df: pd.DataFrame) -> list[tuple[str, float]]:
    """Calcula qué porcentaje de tickets domina cada regla."""
    producto = df["Calidad_Producto"].to_numpy(dtype=float)
    servicio = df["Calidad_Servicio"].to_numpy(dtype=float)
    fuerzas = []
    for producto_label, servicio_label, _ in fl.RULES:
        fuerzas.append(
            np.fmin(
                fl._membership_values(
                    producto, *fl.PRODUCTO_MFS[producto_label]
                ),
                fl._membership_values(
                    servicio, *fl.SERVICIO_MFS[servicio_label]
                ),
            )
        )
    dominante = np.column_stack(fuerzas).argmax(axis=1)
    conteo = np.bincount(dominante, minlength=len(fl.RULES))
    total = max(len(df), 1)
    return [
        (f"R{index}", 100.0 * cantidad / total)
        for index, cantidad in enumerate(conteo, start=1)
    ]


def _activation_rows(producto: float, servicio: float) -> list[dict]:
    """Calcula la fuerza de activación de las nueve reglas para una entrada."""
    rows = []
    for index, (producto_label, servicio_label, propina_label) in enumerate(
        fl.RULES, start=1
    ):
        mu_producto = _membership_degree("producto", producto_label, producto)
        mu_servicio = _membership_degree("servicio", servicio_label, servicio)
        rows.append(
            {
                "regla": f"R{index}",
                "producto": producto_label,
                "servicio": servicio_label,
                "propina": propina_label,
                "mu_producto": mu_producto,
                "mu_servicio": mu_servicio,
                "w_min": min(mu_producto, mu_servicio),
                "w_product": mu_producto * mu_servicio,
            }
        )
    return rows


def _activation_forces_table(producto: float, servicio: float) -> Table:
    """Construye la tabla con la fuerza de activación de las nueve reglas."""
    rows = [["Regla", "Antecedente → consecuente", "w Max-Min", "w Max-Product"]]
    for row in _activation_rows(producto, servicio):
        rows.append(
            [
                row["regla"],
                f"{row['producto']} · {row['servicio']} → {row['propina']}",
                f"{row['w_min']:.2f}",
                f"{row['w_product']:.2f}",
            ]
        )
    return _styled_table(
        rows,
        [1.6 * cm, 9.4 * cm, 3.0 * cm, 3.0 * cm],
        center_columns=(0, 2, 3),
        font_size=7.6,
    )


def _rule_notes() -> list[str]:
    """Redacta la explicación de cada regla con un ejemplo numérico real."""
    simulador = fl.build_mamdani()
    notes = []
    for guide, rule in zip(RULE_GUIDE, fl.RULES):
        regla, lectura, producto, servicio, razon = guide
        producto_label, servicio_label, propina_label = rule
        mu_producto = _membership_degree("producto", producto_label, producto)
        mu_servicio = _membership_degree("servicio", servicio_label, servicio)
        fuerza = min(mu_producto, mu_servicio)
        propina = fl.evaluate_ticket(simulador, producto, servicio)
        notes.append(
            f"<b>{regla} — {lectura}.</b> La regla «IF producto es "
            f"{producto_label} AND servicio es {servicio_label} THEN propina "
            f"es {propina_label}» {razon} Con producto = {producto:g} y "
            f"servicio = {servicio:g}, las membresías son "
            f"{mu_producto:.2f} y {mu_servicio:.2f}, la fuerza de activación "
            f"es {fuerza:.2f} y la salida desdifusificada del motor es "
            f"{propina:.2f} %."
        )
    return notes


# --------------------------------------------------------------------------- #
# Gráficas compartidas
# --------------------------------------------------------------------------- #
def _style_cafe_axes(fig, axes=None) -> None:
    """Aplica fondos, rejilla y tipografía de la cafetería a una figura."""
    fig.patch.set_facecolor(PALETTE["cream"])
    axes = axes if axes is not None else fig.axes
    if not isinstance(axes, (list, tuple, np.ndarray)):
        axes = [axes]
    for ax in np.asarray(axes, dtype=object).ravel():
        if ax is None or not hasattr(ax, "set_facecolor"):
            continue
        ax.set_facecolor("#FFFDF9")
        ax.tick_params(colors=PALETTE["espresso"])
        ax.xaxis.label.set_color(PALETTE["espresso_soft"])
        ax.yaxis.label.set_color(PALETTE["espresso_soft"])
        ax.title.set_color(PALETTE["espresso"])
        for spine in ax.spines.values():
            spine.set_color("#D7C8B8")
        if hasattr(ax, "grid"):
            ax.grid(True, color="#D7C8B8", alpha=0.32, linewidth=0.7)


def _create_binary_threshold_figure() -> plt.Figure:
    """Ilustra el salto artificial de una regla binaria en el umbral 8.0."""
    x = np.linspace(0.0, 10.0, 401)
    y = np.where(x >= 8.0, 20.0, 5.0)
    fig, ax = plt.subplots(figsize=(8.2, 3.9))
    ax.axvspan(0.0, 8.0, color=PALETTE["latte_soft"], alpha=0.45)
    ax.axvspan(8.0, 10.0, color=PALETTE["matcha"], alpha=0.13)
    ax.step(x, y, where="post", color=PALETTE["espresso"], linewidth=2.5)
    ax.scatter([7.9], [5.0], s=90, color=PALETTE["latte"], edgecolor="white",
               linewidth=1.5, zorder=4, label="7.9 → propina baja")
    ax.scatter([8.1], [20.0], s=90, color=PALETTE["matcha"],
               edgecolor="white", linewidth=1.5, zorder=4,
               label="8.1 → propina alta")
    ax.annotate("7.9", (7.9, 5.0), xytext=(-24, 20),
                textcoords="offset points", fontweight="bold",
                color=PALETTE["espresso"])
    ax.annotate("8.1", (8.1, 20.0), xytext=(16, -4),
                textcoords="offset points", fontweight="bold",
                color=PALETTE["matcha_dark"])
    ax.axvline(8.0, color=PALETTE["matcha_dark"], linestyle="--", linewidth=1)
    ax.text(8.05, 2.0, "umbral 8.0", color=PALETTE["matcha_dark"],
            fontsize=8, fontweight="bold")
    ax.set_xlabel("Calidad percibida (0-10)")
    ax.set_ylabel("Propina sugerida (%)")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 24)
    ax.set_title("El problema de la propina binaria",
                 fontweight="bold", pad=10)
    ax.legend(loc="upper left", frameon=True, facecolor="white",
              edgecolor="#D7C8B8", fontsize=8)
    _style_cafe_axes(fig, ax)
    fig.tight_layout()
    return fig


def _create_dataset_scatter(df: pd.DataFrame) -> plt.Figure:
    """Muestra la nube de tickets coloreada por propina Mamdani."""
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    scatter = ax.scatter(
        df["Calidad_Producto"],
        df["Calidad_Servicio"],
        c=df["Propina_Mamdani"],
        cmap=CAFE_CMAP,
        s=24,
        alpha=0.78,
        edgecolors="white",
        linewidths=0.35,
    )
    bar = fig.colorbar(scatter, ax=ax)
    bar.set_label("Propina Mamdani (%)", color=PALETTE["espresso_soft"])
    bar.ax.tick_params(colors=PALETTE["espresso"])
    bar.outline.set_edgecolor("#D7C8B8")
    ax.set_xlabel("Calidad del producto")
    ax.set_ylabel("Calidad del servicio")
    ax.set_xlim(-0.2, 10.2)
    ax.set_ylim(-0.2, 10.2)
    ax.set_title("Distribución de tickets y propina inferida",
                 fontweight="bold", pad=10)
    _style_cafe_axes(fig, ax)
    fig.tight_layout()
    return fig


def _create_comparison_histogram(df: pd.DataFrame) -> plt.Figure:
    """Compara las distribuciones de propina de los tres modelos."""
    fig, ax = plt.subplots(figsize=(8.2, 4.5))
    bins = np.linspace(0, 25, 26)
    ax.hist(
        df["Propina_Real_Simulada"], bins=bins, alpha=0.38,
        color=PALETTE["latte"], label="Real simulada", density=True,
    )
    ax.hist(
        df["Propina_Mamdani"], bins=bins, alpha=0.56,
        color=PALETTE["espresso"], label="Mamdani Max-Min", density=True,
    )
    ax.hist(
        df["Propina_Sugeno"], bins=bins, histtype="step", linewidth=2.1,
        color=PALETTE["matcha"], label="Sugeno TSK", density=True,
    )
    ax.set_xlabel("Propina (%)")
    ax.set_ylabel("Densidad")
    ax.set_title("Distribución de propinas: real, Mamdani y Sugeno",
                 fontweight="bold", pad=10)
    ax.set_xlim(0, 25)
    ax.legend(loc="upper right", frameon=True, facecolor="white",
              edgecolor="#D7C8B8", fontsize=8)
    _style_cafe_axes(fig, ax)
    fig.tight_layout()
    return fig


def _create_surface_figure() -> plt.Figure:
    """Genera la superficie de decisión Mamdani sobre una malla 12 x 12."""
    points = np.linspace(0.0, 10.0, 12)
    x_mesh, y_mesh = np.meshgrid(points, points)
    simulator = fl.build_mamdani()
    z_mesh = np.zeros_like(x_mesh)
    for row in range(x_mesh.shape[0]):
        for col in range(x_mesh.shape[1]):
            z_mesh[row, col] = fl.evaluate_ticket(
                simulator, x_mesh[row, col], y_mesh[row, col]
            )

    fig = plt.figure(figsize=(8.0, 5.7))
    ax = fig.add_subplot(111, projection="3d")
    surface = ax.plot_surface(
        x_mesh, y_mesh, z_mesh, cmap=CAFE_CMAP, linewidth=0.2,
        antialiased=True, alpha=0.95,
    )
    bar = fig.colorbar(surface, ax=ax, shrink=0.64, pad=0.08)
    bar.set_label("Propina (%)", color=PALETTE["espresso_soft"])
    ax.set_xlabel("Calidad del producto")
    ax.set_ylabel("Calidad del servicio")
    ax.set_zlabel("Propina (%)")
    ax.set_zlim(0, 25)
    ax.view_init(elev=27, azim=-128)
    ax.set_title("Superficie de decisión del sistema Mamdani",
                 fontweight="bold", pad=12)
    ax.tick_params(colors=PALETTE["espresso"])
    ax.xaxis.label.set_color(PALETTE["espresso_soft"])
    ax.yaxis.label.set_color(PALETTE["espresso_soft"])
    ax.zaxis.label.set_color(PALETTE["espresso_soft"])
    ax.title.set_color(PALETTE["espresso"])
    fig.patch.set_facecolor(PALETTE["cream"])
    ax.set_facecolor("#FFFDF9")
    pane_color = (0.99, 0.98, 0.96, 0.9)
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.set_facecolor(pane_color)
        axis.pane.set_edgecolor("#D7C8B8")
    fig.tight_layout()
    return fig


# --------------------------------------------------------------------------- #
# Utilidades de composición PDF
# --------------------------------------------------------------------------- #
def _png_bytes(fig: plt.Figure, dpi: int = 170) -> bytes:
    """Convierte una figura Matplotlib en PNG y libera la figura."""
    buffer = io.BytesIO()
    fig.savefig(
        buffer,
        format="png",
        dpi=dpi,
        bbox_inches="tight",
        facecolor=fig.get_facecolor(),
    )
    plt.close(fig)
    return buffer.getvalue()


def _figure_block(
    fig: plt.Figure,
    caption: str,
    width: float = CONTENT_WIDTH * 0.96,
) -> KeepTogether:
    """Crea un bloque indivisible con la figura y su pie de figura."""
    data = _png_bytes(fig)
    with PILImage.open(io.BytesIO(data)) as image:
        px_width, px_height = image.size
    height = width * px_height / max(px_width, 1)
    flowable = Image(io.BytesIO(data), width=width, height=height)
    return KeepTogether(
        [flowable, Paragraph(caption, STYLES["caption"])]
    )


def _asset_image(path: str, max_width: float, max_height: float) -> Image:
    """Carga un logotipo conservando su relación de aspecto."""
    with PILImage.open(path) as image:
        width, height = image.size
    scale = min(max_width / width, max_height / height)
    return Image(path, width=width * scale, height=height * scale)


def _styled_table(
    data,
    col_widths,
    *,
    center_columns: tuple[int, ...] = (),
    header: bool = True,
    font_size: float | None = None,
) -> Table:
    """Construye una tabla con encabezado espresso y filas alternadas."""
    if not data:
        raise ValueError("La tabla debe contener al menos una fila.")

    cell_style = STYLES["table_cell"]
    center_style = STYLES["table_cell_center"]
    if font_size is not None:
        cell_style = ParagraphStyle(
            "SDTableCellCustom",
            parent=cell_style,
            fontSize=font_size,
            leading=font_size * 1.3,
        )
        center_style = ParagraphStyle(
            "SDTableCellCenterCustom",
            parent=center_style,
            fontSize=font_size,
            leading=font_size * 1.3,
        )

    rows = []
    for row_index, row in enumerate(data):
        parsed = []
        for col_index, value in enumerate(row):
            if row_index == 0 and header:
                style = STYLES["table_header"]
            elif col_index in center_columns:
                style = center_style
            else:
                style = cell_style
            parsed.append(Paragraph(str(value), style))
        rows.append(parsed)

    table = Table(
        rows,
        colWidths=col_widths,
        repeatRows=1 if header else 0,
        hAlign="LEFT",
    )
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ("GRID", (0, 0), (-1, -1), 0.3, LATTE_SOFT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT]),
    ]
    if header:
        commands.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), ESPRESSO),
                ("TEXTCOLOR", (0, 0), (-1, 0), CREAM),
                ("LINEBELOW", (0, 0), (-1, 0), 1.2, MATCHA),
            ]
        )
    table.setStyle(TableStyle(commands))
    return table


def _callout(title: str, body: str, accent=MATCHA) -> Table:
    """Crea una caja de decisión o hallazgo con acento de color."""
    content = [
        Paragraph(title, STYLES["callout_title"]),
        Paragraph(body, STYLES["callout_body"]),
    ]
    table = Table([[content]], colWidths=[CONTENT_WIDTH])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LATTE_PALE),
                ("BOX", (0, 0), (-1, -1), 0.55, LATTE_SOFT),
                ("LINEBEFORE", (0, 0), (0, -1), 4.2, accent),
                ("LEFTPADDING", (0, 0), (-1, -1), 11),
                ("RIGHTPADDING", (0, 0), (-1, -1), 11),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return table


def _metric_grid(metrics: dict) -> Table:
    """Construye una cuadrícula de cuatro indicadores ejecutivos."""
    cells = [
        (
            f"{metrics['n']:,}",
            "tickets analizados",
        ),
        (
            f"{metrics['producto']:.2f}",
            "calidad promedio del producto",
        ),
        (
            f"{metrics['servicio']:.2f}",
            "calidad promedio del servicio",
        ),
        (
            f"{metrics['mamdani']:.2f}%",
            "propina Mamdani promedio",
        ),
    ]
    data = [
        [
            [
                Paragraph(value, STYLES["metric_value"]),
                Paragraph(label, STYLES["metric_label"]),
            ]
            for value, label in cells
        ]
    ]
    table = Table(data, colWidths=[CONTENT_WIDTH / 4.0] * 4)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WHITE),
                ("BOX", (0, 0), (-1, -1), 0.45, LATTE_SOFT),
                ("INNERGRID", (0, 0), (-1, -1), 0.35, LATTE_SOFT),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


# --------------------------------------------------------------------------- #
# Plantilla de página y documento
# --------------------------------------------------------------------------- #
def _draw_page(canvas, doc) -> None:
    """Pinta el fondo crema, el encabezado y el pie institucional."""
    canvas.saveState()
    canvas.setFillColor(CREAM)
    canvas.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, stroke=0, fill=1)
    page = canvas.getPageNumber()

    if page == 1:
        canvas.setFillColor(ESPRESSO)
        canvas.rect(0, PAGE_HEIGHT - 0.24 * inch, PAGE_WIDTH,
                    0.24 * inch, stroke=0, fill=1)
        canvas.setStrokeColor(LATTE)
        canvas.setLineWidth(1.1)
        canvas.circle(PAGE_WIDTH - 1.15 * inch, 1.5 * inch, 0.82 * inch)
        canvas.circle(PAGE_WIDTH - 1.15 * inch, 1.5 * inch, 0.55 * inch)
        canvas.setFillColor(LATTE)
        canvas.circle(1.35 * inch, 1.35 * inch, 0.10 * inch,
                      stroke=0, fill=1)
        canvas.setFillColor(MATCHA)
        canvas.circle(PAGE_WIDTH - 2.05 * inch, 2.5 * inch, 0.06 * inch,
                      stroke=0, fill=1)
    else:
        canvas.setFillColor(ESPRESSO)
        canvas.setFont(FONT_BOLD, 7.2)
        canvas.drawString(MARGIN_X, PAGE_HEIGHT - 1.12 * cm,
                          "SISDIFUSOS · EL ARTE DE LA PROPINA")
        canvas.setFillColor(MUTED)
        canvas.setFont(FONT, 6.7)
        canvas.drawRightString(PAGE_WIDTH - MARGIN_X,
                               PAGE_HEIGHT - 1.12 * cm,
                               "Reporte académico · Unidades 1 a 5")
        canvas.setStrokeColor(LATTE_SOFT)
        canvas.setLineWidth(0.55)
        canvas.line(MARGIN_X, PAGE_HEIGHT - 1.35 * cm,
                    PAGE_WIDTH - MARGIN_X, PAGE_HEIGHT - 1.35 * cm)

    canvas.setStrokeColor(LATTE_SOFT)
    canvas.setLineWidth(0.55)
    canvas.line(MARGIN_X, 1.23 * cm, PAGE_WIDTH - MARGIN_X, 1.23 * cm)
    canvas.setFillColor(MATCHA)
    canvas.circle(MARGIN_X + 3.0, 1.02 * cm, 0.055 * cm,
                  stroke=0, fill=1)
    canvas.setFillColor(MUTED)
    canvas.setFont(FONT, 6.7)
    canvas.drawString(
        MARGIN_X + 0.28 * cm,
        0.90 * cm,
        f"TecNM | SisDifusos | Página {page} | {AUTHOR}",
    )
    canvas.restoreState()


class _ReporteDocTemplate(BaseDocTemplate):
    """Documento con índice automático y metadatos institucionales."""

    def __init__(self, filename, **kwargs):
        super().__init__(filename, **kwargs)
        frame = Frame(
            MARGIN_X,
            MARGIN_BOTTOM,
            CONTENT_WIDTH,
            CONTENT_HEIGHT,
            id="contenido",
            leftPadding=0,
            rightPadding=0,
            topPadding=0,
            bottomPadding=0,
        )
        self.addPageTemplates(
            [PageTemplate(id="principal", frames=[frame], onPage=_draw_page)]
        )

    def afterFlowable(self, flowable) -> None:
        """Registra los títulos de nivel 1 y los títulos de tabla."""
        if not isinstance(flowable, Paragraph):
            return
        style_name = flowable.style.name
        if style_name == "SDHeading1":
            self.notify("TOCEntry", (0, flowable.getPlainText(), self.page))
        elif style_name == "SDTableCaption":
            self.notify("TABLAENTRY", (0, flowable.getPlainText(), self.page))


class _TableIndex(TableOfContents):
    """Índice de tablas que escucha notificaciones propias."""

    _notifyKind = "TABLAENTRY"


def _table_index() -> _TableIndex:
    """Construye el índice de tablas con página y guía de puntos."""
    index = _TableIndex(notifyKind="TABLAENTRY")
    index.levelStyles = [STYLES["toc2"]]
    index.dotsMinLevel = 0
    return index


def _h1(text: str) -> Paragraph:
    """Crea un título de unidad registrado en el índice."""
    return Paragraph(text, STYLES["h1"])


def _h2(text: str) -> Paragraph:
    """Crea un subtítulo registrado en el índice."""
    return Paragraph(text, STYLES["h2"])


def _h3(text: str) -> Paragraph:
    """Crea un subtítulo interno sin entrada en el índice."""
    return Paragraph(text, STYLES["h3"])


def _table_title(number: int, title: str) -> Paragraph:
    """Crea el título numerado que antecede a una tabla."""
    return Paragraph(f"Tabla {number}: {title}", STYLES["table_caption"])


def _body(text: str) -> Paragraph:
    """Crea un párrafo justificado del cuerpo."""
    return Paragraph(text, STYLES["body"])


def _bullet(items: list[str]) -> list[Paragraph]:
    """Convierte una lista de ideas en párrafos con viñeta de café."""
    return [
        Paragraph(
            "• " + item,
            ParagraphStyle(
                f"SDBullet{index}",
                parent=STYLES["body_left"],
                leftIndent=12,
                firstLineIndent=-9,
                spaceAfter=3,
            ),
        )
        for index, item in enumerate(items, start=1)
    ]


# --------------------------------------------------------------------------- #
# Bloques narrativos
# --------------------------------------------------------------------------- #
def _cover_story() -> list:
    """Construye la portada institucional del reporte."""
    logo_izquierdo = (
        _asset_image(LOGO_TECNM, 1.8 * cm, 2.3 * cm)
        if os.path.isfile(LOGO_TECNM)
        else ""
    )
    logo_derecho = (
        _asset_image(LOGO_MAESTRIA, 1.8 * cm, 2.3 * cm)
        if os.path.isfile(LOGO_MAESTRIA)
        else ""
    )

    story = []
    if logo_izquierdo or logo_derecho:
        logo_table = Table(
            [[logo_izquierdo, "", logo_derecho]],
            colWidths=[2.0 * cm, CONTENT_WIDTH - 4.0 * cm, 2.0 * cm],
            hAlign="CENTER",
        )
        logo_table.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (0, 0), "LEFT"),
                    ("ALIGN", (2, 0), (2, 0), "RIGHT"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        story.append(logo_table)

    story.append(Spacer(1, 1.9 * cm))
    story.append(
        Paragraph(
            "MAESTRÍA EN INTELIGENCIA ARTIFICIAL · TECNM VIRTUAL",
            STYLES["cover_kicker"],
        )
    )
    story.append(
        Paragraph("☕ SisDifusos:<br/>El Arte de la Propina", STYLES["cover_title"])
    )
    story.append(
        Paragraph(
            "Sistema difuso para estimar propinas a partir de la calidad "
            "del producto y del servicio en una cafetería",
            STYLES["cover_subtitle"],
        )
    )
    story.append(Paragraph(AUTHOR, STYLES["cover_author"]))

    accent = Table([[""]], colWidths=[4.4 * cm], rowHeights=[0.10 * cm])
    accent.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), MATCHA),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, MATCHA_DARK),
            ]
        )
    )
    story.append(accent)
    story.append(Spacer(1, 1.9 * cm))

    meta = [
        ["Materia", SUBJECT],
        ["Correo", EMAIL],
        ["Docente", PROFESSOR],
        ["Institución", INSTITUTION],
        ["Producto", "Reporte académico · Unidades 1 a 5"],
    ]
    meta_table = Table(meta, colWidths=[3.1 * cm, 8.6 * cm], hAlign="CENTER")
    meta_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), FONT_BOLD),
                ("FONTNAME", (1, 0), (1, -1), FONT),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("TEXTCOLOR", (0, 0), (0, -1), ESPRESSO_SOFT),
                ("TEXTCOLOR", (1, 0), (1, -1), INK),
                ("ALIGN", (0, 0), (0, -1), "RIGHT"),
                ("ALIGN", (1, 0), (1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LINEBELOW", (0, 0), (-1, -2), 0.35, LATTE_SOFT),
            ]
        )
    )
    story.append(meta_table)
    story.append(PageBreak())
    return story


def _toc_story() -> list:
    """Construye la página de índice con numeración automática."""
    heading_style = ParagraphStyle(
        "SDTOCHeading",
        parent=STYLES["h1"],
        alignment=TA_LEFT,
    )
    toc = TableOfContents()
    toc.levelStyles = [STYLES["toc1"]]
    toc.dotsMinLevel = 0
    return [
        Paragraph("Índice", heading_style),
        _body(
            "El reporte recorre el problema, los fundamentos de los conjuntos "
            "difusos (Zadeh, 1965), la base de reglas, los motores de "
            "inferencia y el agrupamiento Fuzzy C-Means (Bezdek, 1981). Las "
            "páginas se actualizan automáticamente al compilar el documento."
        ),
        Spacer(1, 0.45 * cm),
        toc,
        Spacer(1, 0.6 * cm),
        _callout(
            "Cómo leer este reporte",
            "Cada unidad parte de una pregunta de diseño y termina con una "
            "decisión técnica. Las cajas color crema resumen decisiones; los "
            "pies de figura indican qué debe observarse en cada gráfica. Las "
            "tablas llevan un título numerado («Tabla N») y se anuncian en el "
            "párrafo anterior para que el lector llegue a ellas con contexto. "
            "Las métricas provienen de los tickets cargados en la aplicación.",
            accent=LATTE,
        ),
        Spacer(1, 0.5 * cm),
        PageBreak(),
        Paragraph("Índice de tablas", heading_style),
        _body(
            "Las tablas del reporte llevan numeración continua y se anuncian "
            "en el texto antes de aparecer; este índice permite localizar "
            "cada una sin recorrer el documento."
        ),
        Spacer(1, 0.3 * cm),
        _table_index(),
        PageBreak(),
    ]


def _executive_summary(metrics: dict) -> list:
    """Construye el resumen ejecutivo con indicadores del dataset."""
    return [
        _h1("Resumen ejecutivo"),
        _body(
            "SisDifusos transforma dos percepciones continuas —calidad del "
            "producto y calidad del servicio— en una propina sugerida dentro "
            "del universo 0-25 %. El sistema evita el corte binario que "
            "asignaría una propina distinta a un ticket con 7.9 y a otro con "
            "8.1, y ofrece una transición gradual entre las categorías baja, "
            "media y alta (Castillo, 2026)."
        ),
        _metric_grid(metrics),
        Spacer(1, 0.42 * cm),
        _body(
            f"El análisis se realizó sobre {metrics['n']:,} tickets. La "
            f"propina Mamdani promedio fue {metrics['mamdani']:.2f} %, "
            f"mientras que la propina real simulada promedio fue "
            f"{metrics['real']:.2f} %. La diferencia absoluta media es de "
            f"{metrics['mae_mamdani']:.2f} puntos porcentuales y la "
            f"correlación entre ambas series es "
            f"{metrics['corr_mamdani']:.2f}. La versión Sugeno (TSK) obtuvo "
            f"un promedio de {metrics['sugeno']:.2f} % y una diferencia "
            f"absoluta media de {metrics['mae_sugeno']:.2f} puntos "
            "(Mamdani, 1974; Takagi &amp; Sugeno, 1985)."
        ),
        _callout(
            "Hallazgo principal",
            "La lógica difusa (Castillo, 2026) conserva la información de "
            "intensidad que una regla binaria descarta. En este dataset, el "
            "resultado es interpretable, trazable por regla y consistente con "
            "la fórmula de propina simulada usada para generar los tickets.",
        ),
        Spacer(1, 0.25 * cm),
        _h2("Lo que el lector encontrará"),
        *_bullet(
            [
                "Una justificación del principio de incompatibilidad de Zadeh "
                "aplicado a la propina (Zadeh, 1973).",
                "La definición formal de las funciones de membresía y sus "
                "propiedades (Zadeh, 1965).",
                "La matriz de relación difusa y la diferencia entre Max-Min y "
                "Max-Product (Mamdani, 1974).",
                "La comparación entre Mamdani y Sugeno, incluida la superficie "
                "de decisión (Mamdani, 1974; Takagi &amp; Sugeno, 1985).",
                "El análisis de clústeres con Fuzzy C-Means y el coeficiente "
                "FPC (Bezdek, 1981).",
                "Una nota explícita sobre por qué Tsukamoto no se usa en este "
                "problema (Tsukamoto, 1979).",
            ]
        ),
        PageBreak(),
    ]


def _unit_one(df: pd.DataFrame, metrics: dict) -> list:
    """Construye la Unidad 1: problema y principio de Zadeh."""
    return [
        _h1("Unidad 1. Introducción"),
        _body(
            "Una cafetería recibe cientos de experiencias heterogéneas. Dos "
            "clientes pueden calificar el mismo espresso con 7.9 y 8.1, pero "
            "una regla binaria con umbral en 8.0 los trataría como "
            "pertenecientes a categorías opuestas. Esa discontinuidad no "
            "representa la percepción humana: la diferencia de dos décimas "
            "no cambia radicalmente la experiencia."
        ),
        _figure_block(
            _create_binary_threshold_figure(),
            "Figura 1. Una regla binaria produce un salto abrupto en el "
            "umbral 8.0; la lógica difusa reemplaza ese salto por una "
            "transición gradual.",
            width=CONTENT_WIDTH * 0.94,
        ),
        _h2("1.1 Principio de incompatibilidad de Zadeh"),
        _body(
            "El principio de incompatibilidad (Zadeh, 1973) sostiene que, a "
            "medida que aumenta la complejidad de un sistema, disminuye "
            "nuestra capacidad de hacer afirmaciones precisas y "
            "significativas sobre él. La propina depende de percepciones, "
            "expectativas, contexto y cultura; exigir una frontera exacta "
            "entre «mala» y «buena» calidad empobrece el modelo. La "
            "alternativa difusa consiste en permitir grados de pertenencia y "
            "razonar con ellos (Zadeh, 1965)."
        ),
        _callout(
            "Decisión de diseño",
            "No se clasifica la calidad como buena o mala antes de calcular "
            "la propina. Se modela directamente el grado de pertenencia a "
            "cada etiqueta lingüística y se combina con reglas IF-THEN.",
            accent=MATCHA,
        ),
        PageBreak(),
        _h2("1.2 Dataset y variables de entrada"),
        _body(
            f"El conjunto de trabajo contiene {metrics['n']:,} tickets. Cada "
            "registro incluye un identificador, la calidad del producto, la "
            "calidad del servicio y la propina real simulada. Los valores de "
            "calidad se encuentran en la escala 0-10; la propina se expresa "
            "como porcentaje entre 0 y 25. La Tabla 1 describe el papel de "
            "cada variable dentro del motor difuso."
        ),
        _table_title(1, "Variables del conjunto de datos"),
        _styled_table(
            [
                ["Variable", "Rango", "Tipo", "Uso en el sistema"],
                ["ID_Ticket", "Texto único", "Identificador",
                 "Trazabilidad del ticket"],
                ["Calidad_Producto", "0 a 10", "Numérica continua",
                 "Antecedente de las reglas"],
                ["Calidad_Servicio", "0 a 10", "Numérica continua",
                 "Antecedente de las reglas"],
                ["Propina_Real_Simulada", "0 a 25 %", "Numérica continua",
                 "Referencia para evaluar el ajuste"],
                ["Propina_Mamdani", "0 a 25 %", "Salida difusa",
                 "Resultado del motor Max-Min"],
            ],
            [4.0 * cm, 3.0 * cm, 3.6 * cm, 6.0 * cm],
            center_columns=(1, 2),
            font_size=7.7,
        ),
        Spacer(1, 0.35 * cm),
        _figure_block(
            _create_dataset_scatter(df),
            "Figura 2. Relación entre las calidades de producto y servicio. "
            "El color representa la propina Mamdani inferida para cada ticket.",
            width=CONTENT_WIDTH * 0.94,
        ),
        _h3("Trazabilidad del dato"),
        _body(
            "La aplicación almacena los tickets en Supabase y mantiene un "
            "respaldo CSV. Para el reporte, los datos se normalizan y las "
            "columnas de inferencia se recalculan si están vacías o en cero. "
            "Este comportamiento permite generar documentos reproducibles sin "
            "modificar la base de datos."
        ),
        PageBreak(),
    ]


def _create_cluster_profile_figure(summary: pd.DataFrame) -> plt.Figure:
    """Compara los perfiles promedio de los clústeres encontrados."""
    fig, ax = plt.subplots(figsize=(8.0, 4.3))
    labels = [f"Clúster {int(value)}" for value in summary["Cluster_Asignado"]]
    positions = np.arange(len(labels))
    width = 0.25
    series = [
        ("Producto", "Promedio_Calidad_Producto", PALETTE["espresso"]),
        ("Servicio", "Promedio_Calidad_Servicio", PALETTE["latte"]),
        ("Propina Mamdani", "Promedio_Propina_Mamdani", PALETTE["matcha"]),
    ]
    for index, (label, column, color) in enumerate(series):
        if column not in summary.columns:
            continue
        ax.bar(
            positions + (index - 1) * width,
            summary[column],
            width=width,
            label=label,
            color=color,
            alpha=0.9,
        )
    ax.set_xticks(positions)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Promedio")
    ax.set_title("Perfil promedio de cada clúster", fontweight="bold", pad=10)
    ax.legend(loc="upper right", frameon=True, facecolor="white",
              edgecolor="#D7C8B8", fontsize=8)
    _style_cafe_axes(fig, ax)
    fig.tight_layout()
    return fig


def _create_agreement_figure(df: pd.DataFrame) -> plt.Figure:
    """Contrasta las salidas Mamdani Max-Min y Max-Product ticket a ticket."""
    fig, ax = plt.subplots(figsize=(7.4, 4.8))
    ax.scatter(
        df["Propina_MaxProduct"],
        df["Propina_Mamdani"],
        color=PALETTE["matcha"],
        alpha=0.48,
        s=22,
        edgecolors="white",
        linewidths=0.3,
        label="Tickets",
    )
    ax.plot([0, 25], [0, 25], color=PALETTE["espresso"], linestyle="--",
            linewidth=1.2, label="Concordancia perfecta")
    difference = (
        df["Propina_Mamdani"] - df["Propina_MaxProduct"]
    ).abs().mean()
    ax.set_xlabel("Propina Max-Product (%)")
    ax.set_ylabel("Propina Max-Min (%)")
    ax.set_xlim(0, 25)
    ax.set_ylim(0, 25)
    ax.set_title(
        f"Max-Min frente a Max-Product · diferencia media {difference:.3f} pp",
        fontweight="bold",
        pad=10,
    )
    ax.legend(loc="upper left", frameon=True, facecolor="white",
              edgecolor="#D7C8B8", fontsize=8)
    _style_cafe_axes(fig, ax)
    fig.tight_layout()
    return fig


def _membership_properties_table() -> Table:
    """Calcula soporte, núcleo, corte alfa y cruce de cada conjunto."""
    definitions = (
        ("Producto", "producto", fl.PRODUCTO_MFS),
        ("Servicio", "servicio", fl.SERVICIO_MFS),
        ("Propina", "propina", fl.PROPINA_MFS),
    )
    universes = fl.get_universes()

    def format_range(value):
        if value is None:
            return "∅"
        return f"[{value[0]:g}, {value[1]:g}]"

    rows = [
        [
            "Variable",
            "Conjunto",
            "Soporte μ > 0",
            "Núcleo μ = 1",
            "Corte α = 0.5",
            "Cruce μ = 0.5",
        ]
    ]
    for variable, key, mfs in definitions:
        universe = universes[key]
        for label, (mf_type, params) in mfs.items():
            values = fl._membership_values(universe, mf_type, params)
            properties = fl.calculate_properties(universe, values)
            crossover = properties["punto_cruce"]
            rows.append(
                [
                    variable,
                    label,
                    format_range(properties["soporte"]),
                    format_range(properties["nucleo"]),
                    format_range(properties["corte_alpha"]),
                    "—" if crossover is None else f"{crossover:g}",
                ]
            )

    return _styled_table(
        rows,
        [1.75 * cm, 2.0 * cm, 2.8 * cm, 2.8 * cm, 3.0 * cm, 2.3 * cm],
        center_columns=(1, 2, 3, 4, 5),
        font_size=7.3,
    )


def _membership_parameters_table() -> Table:
    """Expone los parámetros numéricos de cada función de membresía."""
    definitions = (
        ("Producto", fl.PRODUCTO_MFS),
        ("Servicio", fl.SERVICIO_MFS),
        ("Propina", fl.PROPINA_MFS),
    )
    rows = [["Variable", "Etiqueta", "Tipo", "Parámetros (a, b, c, d)"]]
    for variable, mfs in definitions:
        for label, (mf_type, params) in mfs.items():
            tipo = "Triangular" if mf_type == "trimf" else "Trapezoidal"
            valores = ", ".join(f"{value:g}" for value in params)
            rows.append([variable, label, tipo, valores])
    return _styled_table(
        rows,
        [2.7 * cm, 2.7 * cm, 3.1 * cm, 8.5 * cm],
        center_columns=(0, 1, 2, 3),
        font_size=7.6,
    )


def _unit_two() -> list:
    """Construye la Unidad 2: conjuntos y funciones de membresía."""
    return [
        _h1("Unidad 2. Conjuntos difusos"),
        _body(
            "Un conjunto difuso (Zadeh, 1965) permite que un valor pertenezca "
            "parcialmente a varias etiquetas. Para la calidad del producto, "
            "por ejemplo, un puntaje de 5 puede ser 50 % regular, 20 % malo y "
            "0 % excelente. El grado de pertenencia se representa con una "
            "función μ(x) que toma valores en [0, 1]. Como se muestra en la "
            "Tabla 2, las tres variables comparten esa estructura de tres "
            "etiquetas, aunque la salida cambia de nombre."
        ),
        _table_title(2, "Variables lingüísticas y universos de discurso"),
        _styled_table(
            [
                ["Variable lingüística", "Universo", "Etiquetas",
                 "Tipo de función"],
                ["Calidad del producto", "[0, 10]",
                 "Mala, Regular, Excelente",
                 "Trapezoidal, triangular, trapezoidal"],
                ["Calidad del servicio", "[0, 10]",
                 "Malo, Regular, Excelente",
                 "Trapezoidal, triangular, trapezoidal"],
                ["Propina sugerida", "[0, 25] %",
                 "Baja, Media, Alta",
                 "Trapezoidal, triangular, trapezoidal"],
            ],
            [4.1 * cm, 2.4 * cm, 4.6 * cm, 5.7 * cm],
            center_columns=(1,),
            font_size=7.6,
        ),
        Spacer(1, 0.35 * cm),
        _callout(
            "Convención de nombres",
            "En las gráficas, X representa la calidad del producto e Y la "
            "calidad del servicio. Las etiquetas Mala, Regular y Excelente "
            "se aplican a ambas entradas; la salida se nombra Baja, Media o "
            "Alta para evitar ambigüedad con las variables de entrada.",
            accent=LATTE,
        ),
        Spacer(1, 0.28 * cm),
        _h2("2.1 Semántica de las etiquetas"),
        _body(
            "Una etiqueta lingüística solo resulta útil si el lector conoce "
            "su lectura operativa. La Tabla 3 traduce cada etiqueta a una "
            "interpretación concreta de la cafetería, de modo que las reglas "
            "puedan discutirse con el personal sin ambigüedad."
        ),
        _table_title(3, "Semántica de las etiquetas lingüísticas"),
        _styled_table(
            [
                ["Variable", "Etiqueta", "Interpretación operativa"],
                ["Producto", "Mala",
                 "Puntajes bajos; la experiencia no cumple lo esperado."],
                ["Producto", "Regular",
                 "Puntajes medios; experiencia aceptable con matices."],
                ["Producto", "Excelente",
                 "Puntajes altos; calidad sobresaliente y consistente."],
                ["Servicio", "Malo",
                 "Atención deficiente o poco oportuna."],
                ["Servicio", "Regular",
                 "Atención correcta, sin un rasgo sobresaliente."],
                ["Servicio", "Excelente",
                 "Atención sobresaliente y memorable."],
                ["Propina", "Baja",
                 "Propina conservadora, alrededor de 5 a 10 %."],
                ["Propina", "Media",
                 "Propina moderada, cercana al 12.5 %."],
                ["Propina", "Alta",
                 "Propina generosa, alrededor de 20 a 25 %."],
            ],
            [2.6 * cm, 2.4 * cm, 11.9 * cm],
            center_columns=(0, 1),
            font_size=7.5,
        ),
        PageBreak(),
        _h2("2.2 Funciones de membresía"),
        _body(
            "Las funciones de membresía (Zadeh, 1965) triangulares se definen "
            "con tres parámetros (a, b, c) y las trapezoidales con cuatro "
            "(a, b, c, d). El soporte reúne los valores con membresía "
            "positiva; el núcleo, los valores con membresía igual a uno; el "
            "corte alfa permite obtener un conjunto nítido de umbral. Estas "
            "propiedades hacen que el modelo sea auditable y que sus "
            "fronteras puedan explicarse. La Tabla 4 resume los parámetros "
            "con los que la aplicación construye cada conjunto: cuatro puntos "
            "de quiebre en los extremos y tres en la etiqueta central."
        ),
        _table_title(4, "Parámetros de las funciones de membresía"),
        _membership_parameters_table(),
        Spacer(1, 0.35 * cm),
        _figure_block(
            fl.plot_memberships(),
            "Figura 3. Funciones de membresía del sistema. Las transiciones "
            "suaves evitan que una décima de calidad cambie por completo la "
            "categoría lingüística.",
            width=CONTENT_WIDTH * 0.84,
        ),
        _callout(
            "Elección de funciones",
            "Las funciones trapezoidales de los extremos permiten mesetas "
            "amplias en los valores claramente malos o excelentes. La función "
            "triangular central concentra la mayor certeza en el punto medio. "
            "La forma se eligió por interpretabilidad, no por ajuste "
            "estadístico.",
            accent=LATTE,
        ),
        PageBreak(),
        _h2("2.3 Propiedades de los conjuntos"),
        _body(
            "La Tabla 5 resume las propiedades (Zadeh, 1965) "
            "calculadas sobre los universos discretizados por la aplicación. "
            "Los intervalos están expresados en las unidades de cada "
            "variable; la propina usa puntos porcentuales."
        ),
        _table_title(5, "Propiedades de los conjuntos difusos"),
        _membership_properties_table(),
        Spacer(1, 0.35 * cm),
        _h2("2.4 Operaciones entre conjuntos"),
        _body(
            "La unión se calcula con el máximo, la intersección con el mínimo "
            "y el complemento como 1 − μA(x) (Zadeh, 1965). Estas operaciones "
            "son la base de la composición de reglas. En la figura, A "
            "corresponde a «Mala» y B a «Excelente» para la calidad del "
            "producto."
        ),
        _figure_block(
            fl.plot_set_operations("producto", "Mala", "Excelente"),
            "Figura 4. Unión, intersección y complemento de dos conjuntos "
            "difusos sobre la calidad del producto.",
            width=CONTENT_WIDTH * 0.84,
        ),
        PageBreak(),
    ]


def _unit_three(df: pd.DataFrame, metrics: dict) -> list:
    """Construye la Unidad 3: relaciones, reglas y composición."""
    rules = _rules_dataframe()
    max_difference = float(
        (
            df["Propina_Mamdani"] - df["Propina_MaxProduct"]
        ).abs().max()
    )
    mean_difference = float(
        (
            df["Propina_Mamdani"] - df["Propina_MaxProduct"]
        ).abs().mean()
    )
    fuerzas = _activation_rows(8.0, 9.0)
    dominante = max(fuerzas, key=lambda row: row["w_min"])
    propina_ejemplo = fl.evaluate_ticket(fl.build_mamdani(), 8.0, 9.0)
    propina_transicion = fl.evaluate_ticket(fl.build_mamdani(), 6.5, 5.5)
    transicion = {row["regla"]: row for row in _activation_rows(6.5, 5.5)}
    dominancia = sorted(
        _rule_dominance(df), key=lambda item: item[1], reverse=True
    )
    return [
        _h1("Unidad 3. Relaciones y lógica difusa"),
        _body(
            "Una regla difusa relaciona dos antecedentes con un consecuente. "
            "Para la regla R5, «si el producto es regular y el servicio es "
            "regular, entonces la propina es media», la relación R(x, y) se "
            "construye con la implicación de Mamdani (Mamdani, 1974): el "
            "mínimo entre la membresía del producto y la del servicio."
        ),
        _h3("Matriz de relación difusa"),
        _body(
            "Cada celda de la matriz representa el grado con que la "
            "combinación de calidades activa el antecedente. La zona más "
            "oscura concentra los valores centrales; las esquinas se "
            "desvanecen porque una calidad extrema no pertenece a la etiqueta "
            "«regular»."
        ),
        _figure_block(
            fl.plot_fuzzy_relation_heatmap(rule_index=4),
            "Figura 5. Matriz R(x, y) para la regla R5. El valor de cada "
            "celda es min(μProducto(x), μServicio(y)).",
            width=CONTENT_WIDTH * 0.77,
        ),
        _callout(
            "Lectura de la relación",
            "La matriz no decide todavía la propina: describe la fuerza del "
            "antecedente para cada combinación de entradas. La decisión surge "
            "al componer las nueve relaciones y desdifusificar el consecuente "
            "agregado.",
            accent=LATTE,
        ),
        PageBreak(),
        _h2("3.1 Base de reglas IF-THEN"),
        _body(
            "Las nueve reglas cubren el producto cartesiano de las tres "
            "etiquetas del producto y las tres del servicio. La base es "
            "completa, consistente y fácil de auditar: cada regla tiene un "
            "antecedente lingüístico y un consecuente de propina "
            "(Mamdani, 1974). La Tabla 6 presenta las 9 reglas con una "
            "columna adicional que resume el significado de cada combinación "
            "en la operación de la cafetería."
        ),
        _table_title(6, "Base de reglas IF-THEN (9 reglas)"),
        _styled_table(
            [
                ["Regla", "Producto", "Servicio", "Propina", "Interpretación"],
                *rules[
                    [
                        "Regla",
                        "Producto",
                        "Servicio",
                        "Propina",
                        "Interpretación",
                    ]
                ].values.tolist(),
            ],
            [1.35 * cm, 2.05 * cm, 2.05 * cm, 1.9 * cm, 9.65 * cm],
            center_columns=(0, 1, 2, 3),
            font_size=7.1,
        ),
        Spacer(1, 0.3 * cm),
        _h3("Lectura de cada regla"),
        _body(
            "La Tabla 6 identifica las reglas, pero no explica por qué cada "
            "una conduce a su consecuente. Los párrafos siguientes justifican "
            "las nueve reglas y las ilustran con un ticket concreto; la fuerza "
            "de activación y la propina se calcularon con el motor Mamdani del "
            "propio sistema."
        ),
        *[_body(note) for note in _rule_notes()],
        _body(
            "Las nueve reglas forman una partición completa del espacio de "
            "entrada: cada combinación de etiquetas tiene exactamente una "
            "regla, sin huecos ni contradicciones, y cualquier par de "
            "calificaciones activa al menos una. Esa completitud permite que "
            "el sistema responda en todo el universo [0, 10] × [0, 10] sin "
            "recurrir a un comportamiento por defecto. Cuando dos etiquetas "
            "comparten membresía, el motor activa simultáneamente las reglas "
            "vecinas y las pondera; ahí está la diferencia con un árbol de "
            "decisión, que tendría que elegir una sola rama."
        ),
        _body(
            "La frecuencia de cada regla no es uniforme. En los "
            f"{metrics['n']:,} tickets analizados, {dominancia[0][0]} domina "
            f"en {dominancia[0][1]:.1f} % de los casos, seguida de "
            f"{dominancia[1][0]} con {dominancia[1][1]:.1f} % y de "
            f"{dominancia[2][0]} con {dominancia[2][1]:.1f} %; R5, el punto "
            f"neutro, solo domina en {dict(dominancia)['R5']:.1f} %, porque su "
            "región de influencia es la más estrecha del espacio de entrada. "
            f"Que {dominancia[0][0]} sea la regla más frecuente refuerza la "
            "recomendación de revisarla con el personal: es la decisión que "
            "más tickets afecta."
        ),
        _body(
            "La simetría no es perfecta: una calidad excelente del producto "
            "con un servicio malo conduce a propina media, no alta. Esa "
            "decisión evita que una sola dimensión excepcional compense por "
            "completo una experiencia deficiente. La regla R5 funciona como "
            "punto neutro del sistema."
        ),
        _callout(
            "Trazabilidad de una decisión",
            "Para un ticket con producto 8.1 y servicio 7.9, varias reglas se "
            "activan a la vez. Las etiquetas «Excelente» y «Regular» comparten "
            "membresía en la transición; el motor pondera sus consecuentes en "
            "lugar de elegir uno solo.",
            accent=MATCHA,
        ),
        PageBreak(),
        _h2("3.2 Fuerzas de activación: un ejemplo concreto"),
        _body(
            "Cada regla participa en la decisión con un peso distinto. La "
            "fuerza de activación w<sub>i</sub> de una regla se obtiene "
            "combinando las membresías de su antecedente:"
        ),
        *_bullet(
            [
                "<b>Max-Min</b>: w<sub>i</sub> = min(μ<sub>Producto</sub>(x), "
                "μ<sub>Servicio</sub>(y)).",
                "<b>Max-Product</b>: w<sub>i</sub> = "
                "μ<sub>Producto</sub>(x) × μ<sub>Servicio</sub>(y).",
            ]
        ),
        _body(
            "Para hacer visible el mecanismo se evalúa un ticket con "
            "producto = 8 y servicio = 9. Ambos valores caen en la meseta de "
            "la etiqueta «Excelente», de modo que solo R9 encuentra su "
            "antecedente satisfecho. En la Tabla 7 se muestran las nueve "
            "reglas con su fuerza de activación bajo las dos composiciones."
        ),
        _table_title(
            7, "Fuerzas de activación para producto = 8 y servicio = 9"
        ),
        _activation_forces_table(8.0, 9.0),
        _body(
            "Como se observa en la Tabla 7, solo la regla "
            f"{dominante['regla']} se activa con fuerza "
            f"{dominante['w_min']:.2f}, es decir, el sistema considera que el "
            "cliente tuvo una experiencia excelente en ambos aspectos. Las "
            "reglas R1 a R8 tienen fuerza 0.00 porque ninguna de sus "
            "condiciones se cumple con los valores de entrada. La propina "
            f"desdifusificada para este ticket es {propina_ejemplo:.2f} %, el "
            "centroide de la etiqueta «Alta» y el valor más alto que entrega "
            "el motor, coherente con la satisfacción descrita."
        ),
        _body(
            "La meseta de la función trapezoidal explica por qué el resultado "
            "es tan nítido: cualquier calificación entre 7 y 10 pertenece "
            "plenamente a «Excelente», así que Max-Min y Max-Product coinciden "
            "en 1.00. La diferencia entre ambas composiciones aparece en las "
            "zonas de transición. Con producto = 6.5 y servicio = 5.5 se "
            f"activan R5 (w = {transicion['R5']['w_min']:.2f}), R6 "
            f"(w = {transicion['R6']['w_min']:.2f}), R8 "
            f"(w = {transicion['R8']['w_min']:.2f}) y R9 (w = "
            f"{transicion['R9']['w_min']:.2f}) con el mínimo, mientras que el "
            f"producto atenúa esas fuerzas (R5 = "
            f"{transicion['R5']['w_product']:.2f}, R8 = "
            f"{transicion['R8']['w_product']:.2f}). El mínimo conserva la "
            "condición más débil y el producto castiga la incertidumbre "
            "conjunta, pero ambos mantienen el orden de las reglas."
        ),
        _body(
            "La agregación cierra el ciclo. El consecuente «Alta» se recorta "
            "en el nivel w = 1.00, los recortes se combinan con el máximo y "
            "el centroide del área resultante entrega el valor crisp; para "
            f"este ticket esa cuenta devuelve {propina_ejemplo:.2f} %. Con la "
            "entrada de transición el mismo procedimiento produce "
            f"{propina_transicion:.2f} %, un valor intermedio entre «Media» y "
            "«Alta» que refleja cómo R5, R6, R8 y R9 se reparten la decisión. "
            "El resultado es una propina que crece de forma continua con las "
            "calificaciones, sin saltos en ningún umbral."
        ),
        PageBreak(),
        _h2("3.3 Max-Min frente a Max-Product"),
        _body(
            "La conjunción de antecedentes (Mamdani, 1974) puede "
            "implementarse con el mínimo o con el producto. Max-Min conserva "
            "el valor de la condición más débil; Max-Product atenúa la "
            "activación cuando ambas condiciones son moderadas. En este "
            "sistema, ambas composiciones producen resultados muy cercanos, "
            "lo que aporta estabilidad al modelo. La Tabla 8 cuantifica esa "
            "concordancia sobre los tickets analizados."
        ),
        _figure_block(
            _create_agreement_figure(df),
            "Figura 6. Concordancia entre las salidas Max-Min y Max-Product "
            "para los tickets analizados.",
            width=CONTENT_WIDTH * 0.80,
        ),
        _table_title(8, "Concordancia entre Max-Min y Max-Product"),
        _styled_table(
            [
                ["Indicador", "Valor", "Interpretación"],
                ["Promedio Max-Min", f"{metrics['mamdani']:.3f} %",
                 "Referencia del sistema Mamdani clásico"],
                ["Promedio Max-Product", f"{metrics['maxproduct']:.3f} %",
                 "Composición multiplicativa"],
                ["Diferencia absoluta media", f"{mean_difference:.4f} pp",
                 "Brecha promedio entre ambas composiciones"],
                ["Diferencia absoluta máxima", f"{max_difference:.4f} pp",
                 "Peor caso observado en el dataset"],
                ["Correlación entre motores",
                 f"{_safe_corr(df['Propina_Mamdani'], df['Propina_MaxProduct']):.4f}",
                 "Casi perfecta: las decisiones son equivalentes"],
            ],
            [5.3 * cm, 3.4 * cm, 8.9 * cm],
            center_columns=(1,),
            font_size=7.6,
        ),
        _body(
            "Max-Min se conserva como motor principal porque su lectura es "
            "más directa: la fuerza de una regla nunca supera la condición "
            "menos satisfecha. Max-Product se mantiene como contraste y como "
            "diagnóstico de sensibilidad (Mamdani, 1974)."
        ),
        PageBreak(),
    ]


def _unit_four(df: pd.DataFrame, metrics: dict) -> list:
    """Construye la Unidad 4: Mamdani, Sugeno y superficie de decisión."""
    return [
        _h1("Unidad 4. Modelación difusa"),
        _body(
            "Mamdani y Sugeno comparten la misma base de reglas y la misma "
            "partición lingüística de las entradas. La diferencia está en el "
            "consecuente y en el mecanismo de agregación. Mamdani conserva un "
            "conjunto difuso de salida y lo desdifusifica; Sugeno utiliza una "
            "función crisp que vuelve innecesaria la integración numérica "
            "(Mamdani, 1974; Takagi &amp; Sugeno, 1985). La Tabla 9 compara "
            "ambos motores criterio por criterio."
        ),
        _table_title(9, "Comparación Mamdani vs Sugeno"),
        _styled_table(
            [
                ["Criterio", "Mamdani", "Sugeno (TSK)"],
                ["Consecuente", "Conjunto difuso (Baja, Media, Alta)",
                 "Función constante o lineal de las entradas"],
                ["Agregación", "Max-Min o Max-Product",
                 "Promedio ponderado por fuerzas de activación"],
                ["Desdifusificación", "Centroide del área agregada",
                 "No requiere integración del consecuente"],
                ["Interpretabilidad", "Alta: la salida sigue siendo difusa",
                 "Media: la salida es una función crisp"],
                ["Costo computacional", "Mayor por la integración numérica",
                 "Menor y adecuado para tiempo real"],
                ["Uso en SisDifusos", "Motor principal y comparación visual",
                 "Contraste de velocidad y forma funcional"],
            ],
            [4.0 * cm, 6.7 * cm, 6.9 * cm],
            font_size=7.7,
        ),
        Spacer(1, 0.35 * cm),
        _h2("4.1 El sistema Mamdani"),
        _body(
            "Cada regla (Mamdani, 1974) recorta el conjunto difuso del "
            "consecuente con su fuerza de activación. Los recortes se agregan "
            "con el máximo y el centroide del área resultante produce el "
            "valor crisp. La salida es suave y fácil de explicar, pero exige "
            "evaluar una malla de salida para cada ticket."
        ),
        _h2("4.2 El sistema Sugeno"),
        _body(
            "En TSK (Takagi &amp; Sugeno, 1985), cada regla aporta "
            "z = a·producto + b·servicio + c. La salida final es la suma "
            "ponderada de los z dividida entre la suma de las fuerzas. Al "
            "eliminar la integración, el cálculo es más rápido; a cambio, se "
            "pierde la lectura visual del conjunto difuso de salida."
        ),
        _callout(
            "Decisión de modelación",
            "Mamdani se mantiene como referencia académica y como salida "
            "principal de la app. Sugeno se incluye como contraste: permite "
            "mostrar que dos mecanismos distintos pueden producir decisiones "
            "similares cuando comparten la misma base de conocimiento "
            "(Mamdani, 1974; Takagi &amp; Sugeno, 1985).",
            accent=MATCHA,
        ),
        PageBreak(),
        _h2("4.3 Comparación global"),
        _body(
            "La gráfica compara los promedios de ambos motores sobre todos "
            "los tickets. La Tabla 10 complementa la lectura con el error "
            "medio respecto de la propina real simulada y la correlación "
            "entre series (Mamdani, 1974; Takagi &amp; Sugeno, 1985)."
        ),
        _figure_block(
            fl.plot_mamdani_vs_sugeno(
                df["Propina_Mamdani"], df["Propina_Sugeno"]
            ),
            "Figura 7. Propina promedio sugerida por Mamdani y Sugeno para "
            "el dataset analizado.",
            width=CONTENT_WIDTH * 0.78,
        ),
        _table_title(10, "Métricas comparadas de los tres motores"),
        _styled_table(
            [
                ["Modelo", "Promedio", "Error absoluto medio",
                 "Correlación con la real"],
                ["Mamdani Max-Min", f"{metrics['mamdani']:.3f} %",
                 f"{metrics['mae_mamdani']:.3f} pp",
                 f"{metrics['corr_mamdani']:.3f}"],
                ["Mamdani Max-Product", f"{metrics['maxproduct']:.3f} %",
                 f"{metrics['mae_maxproduct']:.3f} pp",
                 f"{_safe_corr(df['Propina_MaxProduct'], df['Propina_Real_Simulada']):.3f}"],
                ["Sugeno TSK lineal", f"{metrics['sugeno']:.3f} %",
                 f"{metrics['mae_sugeno']:.3f} pp",
                 f"{metrics['corr_sugeno']:.3f}"],
            ],
            [4.8 * cm, 2.8 * cm, 4.6 * cm, 5.4 * cm],
            center_columns=(1, 2, 3),
            font_size=7.7,
        ),
        _body(
            f"La diferencia entre los promedios de Mamdani y Sugeno es de "
            f"{abs(metrics['mamdani'] - metrics['sugeno']):.3f} puntos "
            "porcentuales. La cercanía no implica identidad: Sugeno puede "
            "separarse más en los extremos porque sus consecuentes lineales "
            "extienden la respuesta fuera de las mesetas (Mamdani, 1974; "
            "Takagi &amp; Sugeno, 1985)."
        ),
        PageBreak(),
        _h2("4.4 Superficie de decisión"),
        _body(
            "La superficie muestra cómo cambia la propina al recorrer el "
            "espacio producto-servicio. La pendiente es suave en el centro y "
            "se aplana en los extremos, donde las etiquetas alcanzan "
            "membresía plena. Esta forma es la evidencia visual de que el "
            "sistema no aplica umbrales rígidos (Mamdani, 1974)."
        ),
        _figure_block(
            _create_surface_figure(),
            "Figura 8. Superficie de decisión del motor Mamdani Max-Min "
            "sobre una malla de 12 por 12 combinaciones de calidad.",
            width=CONTENT_WIDTH * 0.82,
        ),
        _callout(
            "Lectura de la superficie",
            "Un aumento de la calidad del servicio eleva la propina, pero el "
            "efecto depende del nivel del producto. La interacción entre "
            "ambas variables es la razón por la que no basta con promediar "
            "las calidades.",
            accent=LATTE,
        ),
        PageBreak(),
        _h2("4.5 Distribución y ajuste"),
        _body(
            "La distribución permite detectar sesgos que un promedio oculta. "
            "Si Mamdani se concentrara en un intervalo estrecho, el sistema "
            "estaría subutilizando la escala; si produjera colas muy largas, "
            "podría estar extrapolando. Aquí se comparan la propina real "
            "simulada, Mamdani y Sugeno (Mamdani, 1974; "
            "Takagi &amp; Sugeno, 1985)."
        ),
        _figure_block(
            _create_comparison_histogram(df),
            "Figura 9. Distribuciones de propina para la referencia real "
            "simulada, Mamdani Max-Min y Sugeno TSK.",
            width=CONTENT_WIDTH * 0.86,
        ),
        _body(
            f"El rango Mamdani va de {metrics['min_mamdani']:.2f} % a "
            f"{metrics['max_mamdani']:.2f} %, con una desviación estándar de "
            f"{metrics['std_mamdani']:.2f} puntos. La cola superior de Sugeno "
            f"alcanza valores más altos por su consecuente lineal; esto "
            "refuerza la conveniencia de mantener a Mamdani como salida "
            "principal cuando se busca interpretabilidad (Mamdani, 1974; "
            "Takagi &amp; Sugeno, 1985)."
        ),
        _callout(
            "Conclusión de la unidad",
            "Ambos motores son viables. Mamdani ofrece una lectura difusa "
            "completa y una superficie estable; Sugeno ofrece velocidad y "
            "una forma funcional compacta. La elección depende del objetivo: "
            "docencia e interpretación favorecen a Mamdani; control embebido "
            "favorece a Sugeno (Mamdani, 1974; Takagi &amp; Sugeno, 1985).",
            accent=MATCHA,
        ),
        PageBreak(),
    ]


def _fpc_interpretation(value: float) -> str:
    """Traduce el coeficiente FPC a una lectura breve."""
    if value >= 0.70:
        return "partición nítida, con pertenencias dominantes claras"
    if value >= 0.50:
        return "partición moderadamente difusa"
    return "partición muy difusa, con tickets compartidos entre clústeres"


def _unit_five(df: pd.DataFrame) -> list:
    """Construye la Unidad 5: Fuzzy C-Means y coeficiente FPC."""
    fcm_figure, clustered, fpc_value = fc.apply_fcm(
        df, n_clusters=3, m=2.0
    )
    if fcm_figure is None or clustered is None:
        raise ValueError(str(fpc_value))

    summary = fc.get_cluster_summary(clustered)
    summary_rows = [
        [
            "Clúster",
            "Tickets",
            "Producto promedio",
            "Servicio promedio",
            "Propina Mamdani",
        ]
    ]
    for row in summary.to_dict(orient="records"):
        summary_rows.append(
            [
                str(int(row["Cluster_Asignado"])),
                f"{int(row['Cantidad_Tickets']):,}",
                f"{row['Promedio_Calidad_Producto']:.2f}",
                f"{row['Promedio_Calidad_Servicio']:.2f}",
                (
                    f"{row['Promedio_Propina_Mamdani']:.2f} %"
                    if "Promedio_Propina_Mamdani" in row
                    else "—"
                ),
            ]
        )

    return [
        _h1("Unidad 5. Clustering difuso"),
        _body(
            "Fuzzy C-Means (FCM) asigna cada ticket a todos los clústeres con "
            "un grado de pertenencia (Bezdek, 1981). A diferencia de K-Means, "
            "un ticket no queda atrapado en una sola frontera: puede ser "
            "72 % del clúster 0 y 18 % del clúster 1. El algoritmo minimiza "
            "una función objetivo ponderada por el exponente de "
            "difusificación m."
        ),
        _body(
            "En SisDifusos se usan las variables Calidad_Producto y "
            "Calidad_Servicio. El objetivo no es predecir la propina, sino "
            "descubrir grupos naturales de experiencia que ayuden a "
            "interpretar el negocio."
        ),
        _figure_block(
            fcm_figure,
            "Figura 10. Fuzzy C-Means con c = 3 y m = 2.0. Las cruces "
            "marcan los centroides y el color indica el clúster dominante.",
            width=CONTENT_WIDTH * 0.86,
        ),
        _callout(
            "Resultado del agrupamiento",
            f"El coeficiente de partición difusa (Bezdek, 1981) es "
            f"FPC = {fpc_value:.3f}, lo que corresponde a una "
            f"{_fpc_interpretation(fpc_value)}. "
            f"Los {len(clustered):,} tickets quedaron distribuidos en tres "
            "perfiles de experiencia.",
            accent=MATCHA,
        ),
        PageBreak(),
        _h2("5.1 Análisis de clústeres"),
        _body(
            "La Tabla 11 resume el tamaño y el perfil de cada grupo. Los "
            "centroides permiten traducir los clústeres a nombres de negocio: "
            "experiencia exigente, experiencia intermedia y experiencia "
            "satisfactoria, según la posición relativa de sus promedios."
        ),
        _table_title(11, "Resumen de clústeres FCM"),
        _styled_table(
            summary_rows,
            [2.3 * cm, 2.4 * cm, 4.3 * cm, 4.3 * cm, 4.3 * cm],
            center_columns=(0, 1, 2, 3, 4),
            font_size=7.8,
        ),
        Spacer(1, 0.35 * cm),
        _figure_block(
            _create_cluster_profile_figure(summary),
            "Figura 11. Perfil promedio de producto, servicio y propina "
            "Mamdani para cada clúster.",
            width=CONTENT_WIDTH * 0.86,
        ),
        _body(
            "El clúster con mayor calidad promedio también concentra la "
            "propina Mamdani más alta; el clúster de menor calidad reúne los "
            "tickets con propina baja. La separación no es perfecta, y esa "
            "gradualidad es precisamente lo que FCM (Bezdek, 1981) está "
            "diseñado a representar."
        ),
        PageBreak(),
        _h2("5.2 Coeficiente de partición difusa"),
        _body(
            "El FPC (Bezdek, 1981) mide qué tan nítida es la partición. Se "
            "calcula como el promedio de la suma de los cuadrados de las "
            "pertenencias de cada ticket. Vale 1 cuando cada ticket pertenece "
            "por completo a un solo clúster y se acerca a 1/c cuando las "
            "pertenencias son uniformes. La Tabla 12 traduce ese valor en una "
            "lectura cualitativa."
        ),
        _figure_block(
            fc.plot_fpc_vs_clusters(df, max_clusters=6),
            "Figura 12. FPC para c = 2 ... 6. El punto latte señala el "
            "número de clústeres con el mayor coeficiente.",
            width=CONTENT_WIDTH * 0.82,
        ),
        _table_title(12, "Lectura del coeficiente de partición difusa"),
        _styled_table(
            [
                ["Lectura del FPC", "Rango", "Interpretación"],
                ["Partición nítida", "FPC ≥ 0.70",
                 "Los tickets tienen un clúster dominante claro."],
                ["Partición moderada", "0.50 ≤ FPC < 0.70",
                 "Existe solapamiento, pero los grupos son distinguibles."],
                ["Partición difusa", "FPC < 0.50",
                 "Los tickets comparten pertenencia entre varios grupos."],
            ],
            [4.8 * cm, 4.3 * cm, 8.4 * cm],
            center_columns=(1,),
            font_size=7.7,
        ),
        _callout(
            "Advertencia metodológica",
            "Un FPC alto no garantiza que los clústeres sean útiles para el "
            "negocio. Siempre debe revisarse la interpretación de los "
            "centroides y el tamaño de cada grupo. El FPC es una señal de "
            "nitidez, no una medida de valor analítico.",
            accent=LATTE,
        ),
        PageBreak(),
    ]


def _tsukamoto_note() -> list:
    """Explica por qué el método de Tsukamoto no se aplica al problema."""
    return [
        _h1("Nota sobre Tsukamoto"),
        _body(
            "El método de Tsukamoto (Tsukamoto, 1979) es una alternativa de "
            "inferencia difusa en la que el consecuente de cada regla es un "
            "conjunto difuso monotónico. La salida de una regla se obtiene "
            "invirtiendo la función de membresía en el nivel de activación "
            "w: z_k = g_k⁻¹(w_k). La salida final es el promedio ponderado "
            "de esos valores crisp."
        ),
        _h3("Requisito estructural"),
        _body(
            "La inversa g_k⁻¹ solo es única si la función de membresía es "
            "estrictamente monótona (Tsukamoto, 1979). Por eso Tsukamoto "
            "suele emplear consecuentes crecientes o decrecientes, no "
            "funciones triangulares o trapezoidales con meseta y dos flancos. "
            "La Tabla 13 contrasta los tres métodos en los criterios que "
            "deciden su viabilidad."
        ),
        _table_title(13, "Comparación entre Mamdani, Sugeno y Tsukamoto"),
        _styled_table(
            [
                ["Aspecto", "Mamdani", "Sugeno", "Tsukamoto"],
                ["Consecuente", "Conjunto difuso",
                 "Función constante o lineal",
                 "Conjunto difuso monotónico"],
                ["Salida de regla", "Recorte difuso",
                 "z evaluado directamente", "Inversa de la membresía"],
                ["Desdifusificación", "Centroide", "Promedio ponderado",
                 "Promedio ponderado de inversas"],
                ["Requisito", "Funciones normales",
                 "Consecuentes evaluables",
                 "Monotonía estricta"],
                ["Uso en SisDifusos", "Sí", "Sí", "No"],
            ],
            [3.6 * cm, 4.1 * cm, 4.4 * cm, 5.2 * cm],
            font_size=7.5,
        ),
        Spacer(1, 0.35 * cm),
        _h2("Por qué no se aplica a la propina"),
        _body(
            "Las etiquetas de propina Baja, Media y Alta se modelan con "
            "funciones trapezoidales y triangulares que suben y bajan. Esa "
            "forma es deliberada: expresa que una propina de 12.5 % es "
            "plenamente media, mientras que 5 % y 20 % dejan de serlo. "
            "Convertir estos conjuntos en funciones monotónicas destruiría "
            "la semántica central del problema (Tsukamoto, 1979)."
        ),
        *_bullet(
            [
                "Una función creciente para «Media» haría que 25 % fuera más "
                "«media» que 12.5 %, lo cual contradice la etiqueta.",
                "Una función decreciente para «Baja» haría que 0 % fuera menos "
                "«baja» que 10 %, también incorrecto.",
                "La inversa de una trapezoidal no es única en su meseta, por "
                "lo que z_k quedaría indeterminado.",
                "Forzar la monotonía exigiría redefinir la salida y perder la "
                "comparabilidad con Mamdani y Sugeno (Mamdani, 1974; "
                "Takagi &amp; Sugeno, 1985).",
            ]
        ),
        _callout(
            "Decisión académica",
            "Tsukamoto (1979) se estudia conceptualmente, pero no se "
            "implementa. Incluirlo con funciones monotónicas artificiales "
            "produciría un modelo formalmente válido y semánticamente pobre. "
            "La transparencia exige explicar esa limitación en lugar de "
            "ocultar un consecuente deformado.",
            accent=MATCHA,
        ),
        PageBreak(),
    ]


def _conclusions(metrics: dict) -> list:
    """Construye las conclusiones generales del proyecto."""
    return [
        _h1("Conclusiones"),
        _body(
            "El proyecto demuestra que un sistema difuso puede resolver un "
            "problema cotidiano sin renunciar a la interpretabilidad "
            "(Castillo, 2026). La propina deja de ser una etiqueta binaria y "
            "se convierte en una salida gradual, coherente con la forma en "
            "que las personas perciben el producto y el servicio."
        ),
        _h2("Sobre el modelado"),
        *_bullet(
            [
                "El principio de incompatibilidad de Zadeh se materializa en "
                "la decisión de no imponer un umbral exacto entre calidades "
                "(Zadeh, 1973).",
                "Las funciones trapezoidales y triangulares cubren el "
                "universo con transiciones suaves y propiedades auditables "
                "(Zadeh, 1965).",
                "Las nueve reglas IF-THEN son suficientes para representar "
                "las combinaciones relevantes sin una explosión combinatorial "
                "(Mamdani, 1974).",
                "Mamdani y Max-Product producen resultados prácticamente "
                "equivalentes, lo que aporta estabilidad al diseño "
                "(Mamdani, 1974).",
            ]
        ),
        _h2("Sobre los resultados"),
        _body(
            f"Con {metrics['n']:,} tickets, Mamdani promedió "
            f"{metrics['mamdani']:.2f} % y Sugeno {metrics['sugeno']:.2f} %. "
            f"El error absoluto medio de Mamdani respecto de la propina real "
            f"simulada fue {metrics['mae_mamdani']:.2f} puntos porcentuales, "
            f"con una correlación de {metrics['corr_mamdani']:.2f}. La "
            "superficie de decisión muestra una transición suave y un "
            "comportamiento estable en los extremos (Mamdani, 1974; "
            "Takagi &amp; Sugeno, 1985)."
        ),
        _h2("Sobre el agrupamiento"),
        _body(
            "Fuzzy C-Means (Bezdek, 1981) identificó tres perfiles de "
            "experiencia. El FPC permite valorar la nitidez de la partición, "
            "pero no sustituye la interpretación de los centroides. El "
            "análisis de clústeres complementa la inferencia: mientras el "
            "motor difuso calcula una propina, el clustering describe "
            "segmentos de clientes."
        ),
        _callout(
            "Conclusión central",
            "La combinación de conjuntos difusos, reglas lingüísticas, "
            "inferencia Mamdani y clustering ofrece un marco completo para "
            "modelar decisiones graduales. El valor no está en una precisión "
            "numérica superior, sino en la transparencia de las decisiones y "
            "en la posibilidad de explicar cada resultado.",
            accent=MATCHA,
        ),
        PageBreak(),
    ]


def _recommendations() -> list:
    """Construye las recomendaciones para siguientes iteraciones."""
    return [
        _h1("Recomendaciones"),
        _body(
            "Las siguientes acciones permiten llevar SisDifusos de un "
            "prototipo académico a un sistema operativo, sin perder la "
            "trazabilidad que lo caracteriza."
        ),
        _body(
            "La Tabla 14 anticipa el plan de acción: cada recomendación se "
            "traduce en un objetivo, un criterio de cierre y una prioridad."
        ),
        _table_title(14, "Plan de acción y decisiones recomendadas"),
        _styled_table(
            [
                ["Acción", "Objetivo", "Criterio de cierre", "Prioridad"],
                ["1. Validar con datos reales",
                 "Calibrar las membresías con propinas observadas",
                 "Error medio contra una línea base", "Alta"],
                ["2. Revisar las reglas con el personal",
                 "Alinear R1-R9 con la operación de la cafetería",
                 "Base de reglas avalada por el responsable", "Alta"],
                ["3. Explorar funciones gaussianas",
                 "Reducir el error sin perder interpretabilidad",
                 "Comparación documentada de variantes", "Media"],
                ["4. Ampliar variables de contexto",
                 "Enriquecer la segmentación de FCM",
                 "FPC y centroides interpretados", "Media"],
                ["5. Automatizar los reportes",
                 "Publicar el PDF y la presentación cada mes",
                 "Generación programada y versionada", "Media"],
            ],
            [4.4 * cm, 5.1 * cm, 5.1 * cm, 2.4 * cm],
            center_columns=(3,),
            font_size=7.1,
        ),
        _h2("1. Validar con datos reales"),
        _body(
            "Sustituir la propina simulada por propinas observadas o por una "
            "encuesta de intención. Con datos reales se podrán calibrar las "
            "funciones de membresía (Zadeh, 1965) y comparar el error del "
            "modelo contra una línea base lineal. La validación debe incluir "
            "segmentación por turno, tipo de cliente y ticket promedio."
        ),
        _h2("2. Ajustar la base de reglas con expertos"),
        _body(
            "Realizar sesiones con personal de la cafetería para revisar las "
            "nueve reglas. La regla R7, que asigna propina media a producto "
            "excelente con servicio malo, es un buen punto de partida para "
            "discutir la ponderación relativa de ambas dimensiones "
            "(Mamdani, 1974)."
        ),
        _h2("3. Explorar funciones de membresía gaussianas"),
        _body(
            "Comparar las funciones de membresía actuales (Zadeh, 1965) con "
            "funciones gaussianas o sigmoideas. Un ajuste por optimización "
            "podría reducir el error, pero debe evaluarse junto con la "
            "pérdida de interpretabilidad. La transparencia es un requisito "
            "del proyecto, no un adorno."
        ),
        _h2("4. Ampliar el análisis de clústeres"),
        _body(
            "Incluir variables de contexto como hora, día de la semana, "
            "monto del ticket y tipo de producto. Antes de agregar "
            "dimensiones, conviene normalizar y analizar correlaciones para "
            "evitar que el clustering (Bezdek, 1981) reproduzca escalas "
            "dominantes."
        ),
        _h2("5. Operacionalizar los reportes"),
        _body(
            "Programar la generación mensual del PDF y de la presentación, "
            "versionar los archivos y registrar la fecha y el tamaño del "
            "dataset usado. Esa trazabilidad es indispensable para comparar "
            "resultados entre periodos y para auditar cambios en las reglas."
        ),
        _callout(
            "Prioridad sugerida",
            "Primero validar con datos reales; después ajustar reglas y "
            "funciones; finalmente automatizar la operación. Invertir ese "
            "orden produciría documentos atractivos sobre supuestos no "
            "verificados.",
            accent=LATTE,
        ),
        PageBreak(),
    ]


def _annex_reproducibility(metrics: dict) -> list:
    """Documenta la arquitectura y los pasos de reproducción."""
    return [
        _h1("Anexo A. Reproducibilidad"),
        _body(
            "SisDifusos es una aplicación Streamlit que delega la lógica en "
            "tres módulos independientes. Esta separación permite probar los "
            "motores sin abrir la interfaz y reutilizar exactamente las "
            "mismas gráficas en el PDF y en la presentación. La Tabla 15 "
            "enumera los componentes y la responsabilidad de cada uno."
        ),
        _table_title(15, "Componentes del sistema"),
        _styled_table(
            [
                ["Componente", "Responsabilidad", "Tecnología"],
                ["app.py", "Navegación, formularios y descargas",
                 "Streamlit"],
                ["data_manager.py", "Supabase, CSV, CRUD y normalización",
                 "supabase-py, pandas"],
                ["fuzzy_logic.py", "Membresías, reglas, Mamdani y Sugeno",
                 "scikit-fuzzy, NumPy"],
                ["fuzzy_clustering.py", "Fuzzy C-Means, FPC y perfiles",
                 "scikit-fuzzy, Matplotlib"],
                ["report_generator.py", "Reporte académico y gráficas base",
                 "ReportLab, Matplotlib"],
                ["pptx_generator.py", "Presentación y versión PDF",
                 "python-pptx, ReportLab"],
            ],
            [4.3 * cm, 8.2 * cm, 5.0 * cm],
            font_size=7.5,
        ),
        Spacer(1, 0.35 * cm),
        _h2("Flujo de generación"),
        *_bullet(
            [
                "La app carga los tickets desde Supabase o desde el respaldo "
                "CSV y los entrega al generador.",
                "El generador normaliza el esquema y comprueba si las "
                "columnas de inferencia contienen resultados distintos de cero.",
                "Si faltan, ejecuta Mamdani, Max-Product y Sugeno sobre una "
                "copia del DataFrame; la base no se modifica "
                "(Mamdani, 1974; Takagi &amp; Sugeno, 1985).",
                "Se calculan métricas, clústeres y figuras con semillas fijas.",
                "ReportLab compone el PDF y python-pptx compone la "
                "presentación; ambos se devuelven como bytes en memoria.",
            ]
        ),
        _h2("Comandos de referencia"),
        _body(
            "Desde la raíz del proyecto, con el entorno virtual activado:"
        ),
        Paragraph(
            "streamlit run app.py<br/>"
            "python -m py_compile engine/report_generator.py "
            "engine/pptx_generator.py app.py",
            ParagraphStyle(
                "SDCode",
                parent=STYLES["body_left"],
                fontName="Courier",
                fontSize=8.2,
                leading=12,
                textColor=ESPRESSO_SOFT,
                backColor=CREAM_DEEP,
                borderPadding=7,
                borderColor=LATTE_SOFT,
                borderWidth=0.4,
            ),
        ),
        Spacer(1, 0.25 * cm),
        _callout(
            "Sin efectos secundarios",
            f"El reporte se generó con {metrics['n']:,} tickets. La "
            "preparación de datos y las gráficas trabajan sobre copias; no "
            "se ejecutan escrituras en Supabase ni se altera el respaldo CSV "
            "durante la generación del PDF o de la presentación.",
            accent=MATCHA,
        ),
        PageBreak(),
    ]


def _annex_glossary() -> list:
    """Presenta un glosario de los términos usados en el reporte."""
    return [
        _h1("Anexo B. Glosario"),
        _body(
            "Los términos siguientes aparecen a lo largo del documento y se "
            "incluyen para facilitar la lectura a personas que se acercan "
            "por primera vez a los sistemas difusos (Zadeh, 1965). La Tabla "
            "16 reúne las definiciones en orden alfabético conceptual."
        ),
        _table_title(16, "Glosario de términos"),
        _styled_table(
            [
                ["Término", "Definición"],
                ["Conjunto difuso",
                 "Conjunto cuyos elementos tienen un grado de pertenencia "
                 "entre 0 y 1."],
                ["Función de membresía",
                 "Regla que asigna a cada valor del universo un grado de "
                 "pertenencia."],
                ["Universo de discurso",
                 "Rango numérico sobre el que se define una variable "
                 "lingüística."],
                ["Antecedente",
                 "Parte de una regla que evalúa las condiciones de entrada."],
                ["Consecuente",
                 "Parte de una regla que describe la salida o acción."],
                ["Fuerza de activación",
                 "Grado con que una regla se cumple para una entrada; "
                 "normalmente min(μA, μB)."],
                ["Desdifusificación",
                 "Conversión de un conjunto difuso de salida en un valor "
                 "crisp."],
                ["Max-Min",
                 "Composición que usa el mínimo para la conjunción y el "
                 "máximo para la agregación."],
                ["Max-Product",
                 "Composición que usa el producto para la conjunción y el "
                 "máximo para la agregación."],
                ["Fuzzy C-Means",
                 "Algoritmo de agrupamiento que asigna pertenencias difusas "
                 "a varios clústeres."],
                ["FPC",
                 "Coeficiente de partición difusa; mide la nitidez de una "
                 "partición."],
                ["Tsukamoto",
                 "Método de inferencia que requiere consecuentes "
                 "monotónicos e invertibles."],
            ],
            [4.2 * cm, 12.8 * cm],
            font_size=7.5,
        ),
        PageBreak(),
    ]


def _annex_sample(df: pd.DataFrame) -> list:
    """Incluye una muestra de tickets con las salidas de los motores."""
    sample = df.head(12)
    rows = [
        [
            "ID_Ticket",
            "Producto",
            "Servicio",
            "Real",
            "Mamdani",
            "Sugeno",
            "Clúster",
        ]
    ]
    for row in sample.to_dict(orient="records"):
        rows.append(
            [
                str(row["ID_Ticket"]),
                f"{row['Calidad_Producto']:.2f}",
                f"{row['Calidad_Servicio']:.2f}",
                f"{row['Propina_Real_Simulada']:.2f}",
                f"{row['Propina_Mamdani']:.2f}",
                f"{row['Propina_Sugeno']:.2f}",
                "—",
            ]
        )
    return [
        _h1("Anexo C. Muestra de tickets"),
        _body(
            "La Tabla 17 presenta los primeros doce tickets del conjunto "
            "analizado. Las columnas Real, Mamdani y Sugeno (Mamdani, 1974; "
            "Takagi &amp; Sugeno, 1985) están expresadas en porcentaje. La "
            "muestra permite verificar manualmente la coherencia entre las "
            "calidades y la propina inferida."
        ),
        _table_title(
            17, "Muestra de doce tickets con las salidas de los motores"
        ),
        _styled_table(
            rows,
            [4.0 * cm, 2.1 * cm, 2.1 * cm, 1.9 * cm, 2.4 * cm, 2.4 * cm,
             2.1 * cm],
            center_columns=(1, 2, 3, 4, 5, 6),
            font_size=7.5,
        ),
        Spacer(1, 0.35 * cm),
        _h3("Trazabilidad de una fila"),
        _body(
            "Para el primer ticket, el motor recibe las calidades de producto "
            "y servicio, calcula la membresía en cada etiqueta, activa las "
            "reglas compatibles y agrega los consecuentes. La propina real "
            "sirve como referencia, no como entrada del motor. Esta "
            "separación evita fuga de información durante la evaluación."
        ),
        _callout(
            "Uso del anexo",
            "La muestra no sustituye una auditoría completa, pero facilita la "
            "revisión académica: un lector puede tomar una fila y repetir el "
            "cálculo con las funciones de membresía descritas en la Unidad 2.",
            accent=LATTE,
        ),
        PageBreak(),
    ]


def _references() -> list:
    """Construye la página de referencias en formato APA numerado."""
    reference_style = ParagraphStyle(
        "SDReference",
        parent=STYLES["body_left"],
        fontSize=8.4,
        leading=12.4,
        leftIndent=16,
        firstLineIndent=-16,
        spaceAfter=6,
        alignment=TA_LEFT,
    )
    references = [
        "[1] Zadeh, L. A. (1965). Fuzzy Sets. <i>Information and Control, "
        "8</i>, 338-353.",
        "[2] Zadeh, L. A. (1973). Outline of a New Approach to the Analysis "
        "of Complex Systems and Decision Processes. <i>IEEE Transactions on "
        "Systems, Man, and Cybernetics, SMC-3</i>(1), 28-44.",
        "[3] Mamdani, E. H. (1974). Applications of Fuzzy Algorithms for "
        "Control of Simple Dynamic Plant. <i>Proceedings of the IEE, "
        "121</i>(12), 1585-1588.",
        "[4] Takagi, T., &amp; Sugeno, M. (1985). Fuzzy Identification of "
        "Systems and Its Applications to Modeling and Control. <i>IEEE "
        "Transactions on Systems, Man, and Cybernetics, 15</i>(1), "
        "116-132.",
        "[5] Bezdek, J. C. (1981). <i>Pattern Recognition with Fuzzy "
        "Objective Function Algorithms</i>. Plenum Press.",
        "[6] Tsukamoto, Y. (1979). An Approach to Fuzzy Reasoning Method. "
        "In <i>Advances in Fuzzy Set Theory and Applications</i>.",
        "[7] Castillo, O. (2026). <i>Apuntes de la materia Sistemas Difusos "
        "Inteligentes</i>. TecNM.",
    ]
    return [
        _h1("Referencias"),
        _body(
            "Las fuentes se presentan numeradas en formato APA y se citan en "
            "el texto como (Autor, Año). Cada entrada conserva la información "
            "completa de la obra consultada durante el desarrollo del "
            "proyecto."
        ),
        Spacer(1, 0.25 * cm),
        *[Paragraph(reference, reference_style) for reference in references],
    ]


def _build_thesis_story(df: pd.DataFrame) -> tuple[list, dict]:
    """Ensambla el contenido completo del reporte académico."""
    metrics = _metrics(df)
    story = []
    story.extend(_cover_story())
    story.extend(_toc_story())
    story.extend(_executive_summary(metrics))
    story.extend(_unit_one(df, metrics))
    story.extend(_unit_two())
    story.extend(_unit_three(df, metrics))
    story.extend(_unit_four(df, metrics))
    story.extend(_unit_five(df))
    story.extend(_tsukamoto_note())
    story.extend(_conclusions(metrics))
    story.extend(_recommendations())
    story.extend(_annex_reproducibility(metrics))
    story.extend(_annex_glossary())
    story.extend(_annex_sample(df))
    story.extend(_references())
    return story, metrics


def generate_thesis_pdf(df) -> bytes:
    """Genera el reporte académico de SisDifusos como bytes PDF.

    Args:
        df: DataFrame con los tickets. Se aceptan los nombres de la app o de
            Supabase.

    Returns:
        bytes: Contenido del PDF listo para ``st.download_button``.

    Raises:
        TypeError: Si ``df`` no es un DataFrame.
        ValueError: Si no hay tickets válidos o falla la composición.
    """
    prepared = _prepare_dataframe(df)
    story, _ = _build_thesis_story(prepared)
    buffer = io.BytesIO()
    document = _ReporteDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=MARGIN_TOP,
        bottomMargin=MARGIN_BOTTOM,
        title="SisDifusos: El Arte de la Propina",
        author=AUTHOR,
        subject=SUBJECT,
        keywords=f"SisDifusos · {EMAIL}",
        creator="SisDifusos · ReportLab",
    )
    document.multiBuild(story)
    pdf_bytes = buffer.getvalue()
    if not pdf_bytes:
        raise ValueError("ReportLab devolvió un PDF vacío.")
    return pdf_bytes

