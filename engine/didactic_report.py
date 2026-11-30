"""Reporte didáctico de análisis y toma de decisiones para la cafetería.

Este documento traduce los resultados de los motores difusos a un lenguaje
orientado a dueños de cafetería. No sustituye al reporte académico: lo
complementa con fichas de negocio, recomendaciones accionables y un plan de
acción priorizado.

La función pública principal es :func:`generate_didactic_pdf`, que devuelve
los bytes del PDF listos para ``st.download_button``.
"""

from __future__ import annotations

import html
import io
import os
from datetime import date

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image as RLImage,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from . import fuzzy_clustering as fc
from . import fuzzy_logic as fl

# --------------------------------------------------------------------------- #
# Paleta, geometría y datos institucionales
# --------------------------------------------------------------------------- #
ESPRESSO = colors.HexColor("#3E2723")
ESPRESSO_SOFT = colors.HexColor("#5D4037")
CREAM = colors.HexColor("#FDFBF7")
CREAM_DEEP = colors.HexColor("#F5EFE6")
LATTE = colors.HexColor("#D4A373")
LATTE_SOFT = colors.HexColor("#EAD8C2")
MATCHA = colors.HexColor("#4CAF50")
MATCHA_DARK = colors.HexColor("#2E7D32")
INK = colors.HexColor("#2B1B17")
MUTED = colors.HexColor("#7A6258")
WHITE = colors.HexColor("#FFFFFF")
TABLE_ALT = colors.HexColor("#FFFDF9")

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN_X = 1.9 * cm
MARGIN_TOP = 1.9 * cm
MARGIN_BOTTOM = 1.8 * cm
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN_X
CONTENT_HEIGHT = PAGE_HEIGHT - MARGIN_TOP - MARGIN_BOTTOM

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
LOGO_TECNM = os.path.join(ASSETS_DIR, "logo_tecnm_virtual.png")
LOGO_MAESTRIA = os.path.join(ASSETS_DIR, "logo_maestria_ia.png")

AUTHOR = "Lic. Raygoza Flores Gabriel"
EMAIL = "lm26210061@tectijuana.edu.mx"
SUBJECT = "Sistemas Difusos Inteligentes"
INSTITUTION = "TecNM Virtual · Maestría en Inteligencia Artificial"

TITLE = (
    "Reporte de Análisis y Toma de Decisiones: "
    "El Arte de la Propina"
)


def _font_path(filename: str) -> str:
    """Devuelve la ruta de una fuente incluida con Matplotlib."""
    return os.path.join(matplotlib.get_data_path(), "fonts", "ttf", filename)


def _register_fonts() -> tuple[str, str, str]:
    """Registra DejaVu Sans para conservar tildes y símbolos matemáticos."""
    registered = set(pdfmetrics.getRegisteredFontNames())
    family = (
        ("SDDidactic", "DejaVuSans.ttf"),
        ("SDDidactic-Bold", "DejaVuSans-Bold.ttf"),
        ("SDDidactic-Oblique", "DejaVuSans-Oblique.ttf"),
    )
    for name, filename in family:
        if name not in registered:
            pdfmetrics.registerFont(TTFont(name, _font_path(filename)))
    return "SDDidactic", "SDDidactic-Bold", "SDDidactic-Oblique"


FONT, FONT_BOLD, FONT_ITALIC = _register_fonts()

def _build_styles() -> dict[str, ParagraphStyle]:
    """Construye los estilos tipográficos del reporte didáctico."""
    base = getSampleStyleSheet()
    return {
        "cover_kicker": ParagraphStyle(
            "SDDCoverKicker",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=8.8,
            leading=12,
            textColor=LATTE,
            alignment=TA_CENTER,
            spaceAfter=13,
        ),
        "cover_title": ParagraphStyle(
            "SDDCoverTitle",
            parent=base["Title"],
            fontName=FONT_BOLD,
            fontSize=25,
            leading=31,
            textColor=ESPRESSO,
            alignment=TA_CENTER,
            spaceAfter=12,
        ),
        "cover_subtitle": ParagraphStyle(
            "SDDCoverSubtitle",
            parent=base["Normal"],
            fontName=FONT_ITALIC,
            fontSize=13,
            leading=18,
            textColor=ESPRESSO_SOFT,
            alignment=TA_CENTER,
            spaceAfter=16,
        ),
        "cover_meta": ParagraphStyle(
            "SDDCoverMeta",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=9,
            leading=14,
            textColor=INK,
            alignment=TA_CENTER,
        ),
        "h1": ParagraphStyle(
            "SDDH1",
            parent=base["Heading1"],
            fontName=FONT_BOLD,
            fontSize=19,
            leading=24,
            textColor=ESPRESSO,
            spaceBefore=0,
            spaceAfter=9,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "SDDH2",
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
            "SDDH3",
            parent=base["Heading3"],
            fontName=FONT_BOLD,
            fontSize=10.2,
            leading=13,
            textColor=ESPRESSO,
            spaceBefore=5,
            spaceAfter=3,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "SDDBody",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=9.5,
            leading=14.2,
            textColor=INK,
            alignment=TA_JUSTIFY,
            spaceAfter=5,
        ),
        "body_left": ParagraphStyle(
            "SDDBodyLeft",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=9.5,
            leading=14.2,
            textColor=INK,
            alignment=TA_LEFT,
            spaceAfter=3,
        ),
        "small": ParagraphStyle(
            "SDDSmall",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=8.1,
            leading=11.5,
            textColor=MUTED,
            alignment=TA_LEFT,
        ),
        "caption": ParagraphStyle(
            "SDDCaption",
            parent=base["Normal"],
            fontName=FONT_ITALIC,
            fontSize=7.8,
            leading=10.6,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceBefore=3,
            spaceAfter=7,
        ),
        "table_header": ParagraphStyle(
            "SDDTableHeader",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=8,
            leading=10.2,
            textColor=CREAM,
            alignment=TA_LEFT,
        ),
        "table_cell": ParagraphStyle(
            "SDDTableCell",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=8,
            leading=10.6,
            textColor=INK,
            alignment=TA_LEFT,
        ),
        "table_cell_center": ParagraphStyle(
            "SDDTableCellCenter",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=8,
            leading=10.6,
            textColor=INK,
            alignment=TA_CENTER,
        ),
        "callout_title": ParagraphStyle(
            "SDDCalloutTitle",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=9.6,
            leading=12.5,
            textColor=ESPRESSO,
            spaceAfter=3,
        ),
        "callout_body": ParagraphStyle(
            "SDDCalloutBody",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=8.7,
            leading=12.4,
            textColor=ESPRESSO,
            alignment=TA_JUSTIFY,
        ),
        "metric_value": ParagraphStyle(
            "SDDMetricValue",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=16,
            leading=19,
            textColor=ESPRESSO,
            alignment=TA_CENTER,
        ),
        "metric_label": ParagraphStyle(
            "SDDMetricLabel",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=7.2,
            leading=9.4,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
        "glossary_term": ParagraphStyle(
            "SDDGlossaryTerm",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=10,
            leading=13,
            textColor=ESPRESSO,
            alignment=TA_LEFT,
        ),
    }


STYLES = _build_styles()

# --------------------------------------------------------------------------- #
# Preparación de datos y métricas de negocio
# --------------------------------------------------------------------------- #
_ALIASES = {
    "id_ticket": "ID_Ticket",
    "calidad_producto": "Calidad_Producto",
    "calidad_servicio": "Calidad_Servicio",
    "propina_mamdani": "Propina_Mamdani",
    "propina_maxproduct": "Propina_MaxProduct",
    "propina_sugeno": "Propina_Sugeno",
    "propina_real_simulada": "Propina_Real_Simulada",
}


def _prepare_dataframe(df) -> pd.DataFrame:
    """Normaliza el dataset y garantiza las columnas de inferencia.

    Acepta los nombres de la aplicación o de Supabase. Si faltan Mamdani o
    Sugeno, se calculan sin modificar el DataFrame original.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Se esperaba un pandas.DataFrame con tickets.")

    prepared = df.rename(columns=_ALIASES).copy()
    requeridas = ("Calidad_Producto", "Calidad_Servicio")
    faltantes = [col for col in requeridas if col not in prepared.columns]
    if faltantes:
        raise ValueError(
            "El DataFrame debe incluir las columnas: "
            + ", ".join(faltantes)
            + "."
        )

    for columna in (
        "Calidad_Producto",
        "Calidad_Servicio",
        "Propina_Mamdani",
        "Propina_MaxProduct",
        "Propina_Sugeno",
        "Propina_Real_Simulada",
    ):
        if columna in prepared.columns:
            prepared[columna] = pd.to_numeric(
                prepared[columna], errors="coerce"
            )

    for columna in requeridas:
        prepared[columna] = prepared[columna].clip(0.0, 10.0)

    prepared = prepared.dropna(subset=list(requeridas)).reset_index(drop=True)
    if prepared.empty:
        raise ValueError(
            "El dataset no contiene tickets con calidades numéricas válidas."
        )

    if "Propina_Real_Simulada" not in prepared.columns:
        prepared["Propina_Real_Simulada"] = np.nan
    faltante_real = prepared["Propina_Real_Simulada"].isna()
    prepared.loc[faltante_real, "Propina_Real_Simulada"] = (
        (
            prepared.loc[faltante_real, "Calidad_Producto"]
            + prepared.loc[faltante_real, "Calidad_Servicio"]
        )
        / 2.0
        * 2.5
    ).round(2)

    mamdani = prepared.get("Propina_Mamdani")
    mamdani_invalida = (
        mamdani is None
        or mamdani.isna().all()
        or float(mamdani.abs().max()) < 1e-12
    )
    if mamdani_invalida:
        prepared = fl.apply_system_to_dataset(
            prepared, include_sugeno=False
        )

    sugeno = prepared.get("Propina_Sugeno")
    sugeno_invalida = (
        sugeno is None
        or sugeno.isna().all()
        or float(sugeno.abs().max()) < 1e-12
    )
    if sugeno_invalida:
        motor = fl.build_sugeno("lineal")
        valores = []
        for producto, servicio in zip(
            prepared["Calidad_Producto"], prepared["Calidad_Servicio"]
        ):
            try:
                valores.append(
                    float(motor.evaluate(float(producto), float(servicio))[0])
                )
            except (TypeError, ValueError):
                valores.append(np.nan)
        prepared["Propina_Sugeno"] = valores

    for columna in (
        "Propina_Mamdani",
        "Propina_MaxProduct",
        "Propina_Sugeno",
        "Propina_Real_Simulada",
    ):
        if columna not in prepared.columns:
            prepared[columna] = 0.0
        prepared[columna] = pd.to_numeric(
            prepared[columna], errors="coerce"
        ).fillna(0.0)

    if "ID_Ticket" not in prepared.columns:
        prepared["ID_Ticket"] = [
            f"TICKET-{indice:05d}" for indice in range(1, len(prepared) + 1)
        ]
    else:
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
    if (
        valid.sum() < 2
        or first[valid].nunique() < 2
        or second[valid].nunique() < 2
    ):
        return 0.0
    return float(first[valid].corr(second[valid]))


def _impact(df: pd.DataFrame, column: str) -> float:
    """Estima cuántos puntos de propina separan el tercio bajo del alto."""
    data = df[[column, "Propina_Mamdani"]].dropna()
    if len(data) < 6 or data[column].nunique() < 2:
        return 0.0
    q_low = float(data[column].quantile(0.33))
    q_high = float(data[column].quantile(0.67))
    low_group = data.loc[data[column] <= q_low, "Propina_Mamdani"]
    high_group = data.loc[data[column] >= q_high, "Propina_Mamdani"]
    if low_group.empty or high_group.empty:
        return 0.0
    return max(0.0, float(high_group.mean() - low_group.mean()))


def _metrics(df: pd.DataFrame) -> dict:
    """Resume los indicadores que se muestran en el documento."""
    n = len(df)
    producto = _safe_mean(df["Calidad_Producto"])
    servicio = _safe_mean(df["Calidad_Servicio"])
    mamdani = _safe_mean(df["Propina_Mamdani"])
    sugeno = _safe_mean(df["Propina_Sugeno"])
    real = _safe_mean(df["Propina_Real_Simulada"])
    impacto_producto = _impact(df, "Calidad_Producto")
    impacto_servicio = _impact(df, "Calidad_Servicio")
    if abs(impacto_producto - impacto_servicio) < 0.15:
        variable_clave = "equilibrado"
    elif impacto_servicio > impacto_producto:
        variable_clave = "servicio"
    else:
        variable_clave = "producto"

    return {
        "n": n,
        "producto": producto,
        "servicio": servicio,
        "calidad_ticket": (producto + servicio) / 2.0,
        "mamdani": mamdani,
        "sugeno": sugeno,
        "real": real,
        "diferencia": abs(mamdani - sugeno),
        "std_mamdani": _safe_std(df["Propina_Mamdani"]),
        "std_sugeno": _safe_std(df["Propina_Sugeno"]),
        "alta": float((df["Propina_Mamdani"] >= 15.0).mean() * 100.0),
        "baja": float((df["Propina_Mamdani"] <= 10.0).mean() * 100.0),
        "impacto_producto": impacto_producto,
        "impacto_servicio": impacto_servicio,
        "variable_clave": variable_clave,
        "corr_producto": _safe_corr(
            df["Calidad_Producto"], df["Propina_Mamdani"]
        ),
        "corr_servicio": _safe_corr(
            df["Calidad_Servicio"], df["Propina_Mamdani"]
        ),
        "generado": date.today().strftime("%d/%m/%Y"),
    }


def _quality_label(value: float) -> str:
    """Traduce una calidad 0-10 a una etiqueta lingüística."""
    if value < 3.5:
        return "baja"
    if value < 6.5:
        return "regular"
    return "excelente"


def _tip_label(value: float) -> str:
    """Traduce una propina 0-25 a una etiqueta lingüística."""
    if value < 10.0:
        return "baja"
    if value < 15.0:
        return "media"
    return "alta"


def _fmt_pct(value: float) -> str:
    """Formatea un porcentaje con un decimal."""
    return f"{value:.1f}%"


def _esc(value) -> str:
    """Escapa texto dinámico para usarlo en un Paragraph."""
    return html.escape(str(value), quote=False)

# --------------------------------------------------------------------------- #
# Gráficas y utilidades de composición
# --------------------------------------------------------------------------- #
def _png_bytes(fig: plt.Figure, dpi: int = 170) -> bytes:
    """Convierte una figura en PNG y siempre libera la figura."""
    buffer = io.BytesIO()
    try:
        fig.savefig(
            buffer,
            format="png",
            dpi=dpi,
            bbox_inches="tight",
            facecolor=fig.get_facecolor(),
        )
        return buffer.getvalue()
    finally:
        plt.close(fig)


def _figure_block(
    fig: plt.Figure,
    caption: str,
    width: float = CONTENT_WIDTH * 0.96,
) -> list:
    """Crea un bloque con la figura y su pie, sin partirla entre páginas."""
    data = _png_bytes(fig)
    with PILImage.open(io.BytesIO(data)) as image:
        px_width, px_height = image.size
    height = width * px_height / max(px_width, 1)
    flowable = RLImage(io.BytesIO(data), width=width, height=height)
    return [flowable, Paragraph(caption, STYLES["caption"])]


def _asset_image(path: str, max_width: float, max_height: float):
    """Carga un logotipo conservando su relación de aspecto."""
    if not os.path.isfile(path):
        return ""
    with PILImage.open(path) as image:
        width, height = image.size
    scale = min(max_width / max(width, 1), max_height / max(height, 1))
    return RLImage(path, width=width * scale, height=height * scale)


def _style_axes(fig, axes=None) -> None:
    """Aplica la paleta de la cafetería a una figura de Matplotlib."""
    fig.patch.set_facecolor("#FDFBF7")
    axes = axes if axes is not None else fig.axes
    if not isinstance(axes, (list, tuple, np.ndarray)):
        axes = [axes]
    for ax in np.asarray(axes, dtype=object).ravel():
        if ax is None or not hasattr(ax, "set_facecolor"):
            continue
        ax.set_facecolor("#FFFDF9")
        ax.tick_params(colors="#3E2723")
        ax.xaxis.label.set_color("#5D4037")
        ax.yaxis.label.set_color("#5D4037")
        ax.title.set_color("#3E2723")
        for spine in ax.spines.values():
            spine.set_color("#D7C8B8")
        if hasattr(ax, "grid"):
            ax.grid(True, color="#D7C8B8", alpha=0.32, linewidth=0.7)


def _plot_tip_histogram(df: pd.DataFrame) -> plt.Figure:
    """Compara las distribuciones de propina de Mamdani y Sugeno."""
    fig, ax = plt.subplots(figsize=(8.4, 4.5))
    bins = np.linspace(0.0, 25.0, 21)
    ax.hist(
        df["Propina_Mamdani"],
        bins=bins,
        color="#4CAF50",
        alpha=0.52,
        edgecolor="white",
        linewidth=0.7,
        label="Mamdani (Max-Min)",
    )
    ax.hist(
        df["Propina_Sugeno"],
        bins=bins,
        histtype="step",
        color="#3E2723",
        linewidth=2.1,
        label="Sugeno (TSK)",
    )
    media_mamdani = float(df["Propina_Mamdani"].mean())
    media_sugeno = float(df["Propina_Sugeno"].mean())
    ax.axvline(
        media_mamdani,
        color="#2E7D32",
        linestyle="--",
        linewidth=1.5,
        label=f"Promedio Mamdani ({media_mamdani:.1f}%)",
    )
    ax.axvline(
        media_sugeno,
        color="#D4A373",
        linestyle=":",
        linewidth=1.9,
        label=f"Promedio Sugeno ({media_sugeno:.1f}%)",
    )
    ax.set_xlabel("Propina sugerida (%)")
    ax.set_ylabel("Cantidad de tickets")
    ax.set_xlim(0, 25)
    ax.set_title(
        "¿Cuánto se repite cada nivel de propina?",
        fontweight="bold",
        pad=10,
    )
    ax.legend(
        loc="upper right",
        frameon=True,
        facecolor="white",
        edgecolor="#D7C8B8",
        fontsize=8,
    )
    _style_axes(fig, ax)
    fig.tight_layout()
    return fig


_QUALITY_ORDER = ("Mala", "Regular", "Excelente")
_SERVICE_ORDER = ("Malo", "Regular", "Excelente")


def _linguistic_quality(value: float, service: bool = False) -> str:
    """Devuelve la etiqueta Mamdani más cercana a una calidad promedio."""
    if value < 3.5:
        return "Malo" if service else "Mala"
    if value < 6.5:
        return "Regular"
    return "Excelente"


def _dominant_rule(df: pd.DataFrame) -> tuple[int, tuple]:
    """Elige la regla que mejor representa el ticket promedio."""
    producto = _linguistic_quality(_safe_mean(df["Calidad_Producto"]))
    servicio = _linguistic_quality(
        _safe_mean(df["Calidad_Servicio"]), service=True
    )
    index = _QUALITY_ORDER.index(producto) * 3 + _SERVICE_ORDER.index(servicio)
    return index, fl.RULES[index]


# --------------------------------------------------------------------------- #
# Componentes visuales del PDF
# --------------------------------------------------------------------------- #
def _h1(text: str) -> Paragraph:
    """Crea un título principal."""
    return Paragraph(text, STYLES["h1"])


def _h2(text: str) -> Paragraph:
    """Crea un subtítulo."""
    return Paragraph(text, STYLES["h2"])


def _body(text: str) -> Paragraph:
    """Crea un párrafo de cuerpo."""
    return Paragraph(text, STYLES["body"])


def _bullets(items: list[str], style: str = "body_left") -> list:
    """Convierte una lista de ideas en párrafos con viñeta."""
    return [
        Paragraph(
            "• " + item,
            ParagraphStyle(
                f"SDDBullet{index}",
                parent=STYLES[style],
                leftIndent=12,
                firstLineIndent=-9,
                spaceAfter=3,
            ),
        )
        for index, item in enumerate(items, start=1)
    ]


def _callout(title: str, body: str, accent=MATCHA) -> Table:
    """Crea una caja crema con borde Latte y acento verde."""
    content = [
        Paragraph(title, STYLES["callout_title"]),
        Paragraph(body, STYLES["callout_body"]),
    ]
    table = Table([[content]], colWidths=[CONTENT_WIDTH])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), CREAM),
                ("BOX", (0, 0), (-1, -1), 0.85, LATTE),
                ("LINEBEFORE", (0, 0), (0, -1), 4.4, accent),
                ("LEFTPADDING", (0, 0), (-1, -1), 11),
                ("RIGHTPADDING", (0, 0), (-1, -1), 11),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return table


def _decision_box(items: list[str]) -> Table:
    """Crea la caja de recomendaciones accionables."""
    content = [Paragraph("Caja de decisiones", STYLES["callout_title"])]
    content.extend(_bullets(items, style="callout_body"))
    table = Table([[content]], colWidths=[CONTENT_WIDTH])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FDFBF7")),
                ("BOX", (0, 0), (-1, -1), 0.9, LATTE),
                ("LINEBEFORE", (0, 0), (0, -1), 4.6, MATCHA),
                ("LEFTPADDING", (0, 0), (-1, -1), 11),
                ("RIGHTPADDING", (0, 0), (-1, -1), 11),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return table


def _styled_table(
    data,
    col_widths,
    *,
    center_columns: tuple[int, ...] = (),
    header: bool = True,
) -> Table:
    """Construye una tabla con encabezado espresso y filas alternadas."""
    if not data:
        raise ValueError("La tabla debe contener al menos una fila.")
    rows = []
    for row_index, row in enumerate(data):
        parsed = []
        for col_index, value in enumerate(row):
            if row_index == 0 and header:
                style = STYLES["table_header"]
            elif col_index in center_columns:
                style = STYLES["table_cell_center"]
            else:
                style = STYLES["table_cell"]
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
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("GRID", (0, 0), (-1, -1), 0.3, LATTE_SOFT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT]),
    ]
    if header:
        commands.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), ESPRESSO),
                ("LINEBELOW", (0, 0), (-1, 0), 1.2, MATCHA),
            ]
        )
    table.setStyle(TableStyle(commands))
    return table


def _metric_grid(cells: list[tuple[str, str]], columns: int = 3) -> Table:
    """Construye una cuadrícula de indicadores ejecutivos."""
    rows = []
    for start in range(0, len(cells), columns):
        row = []
        for value, label in cells[start:start + columns]:
            row.append(
                [
                    Paragraph(value, STYLES["metric_value"]),
                    Paragraph(label, STYLES["metric_label"]),
                ]
            )
        while len(row) < columns:
            row.append("")
        rows.append(row)
    table = Table(
        rows,
        colWidths=[CONTENT_WIDTH / columns] * columns,
        hAlign="LEFT",
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WHITE),
                ("BOX", (0, 0), (-1, -1), 0.45, LATTE_SOFT),
                ("INNERGRID", (0, 0), (-1, -1), 0.35, LATTE_SOFT),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table

def _draw_page(canvas, doc) -> None:
    """Pinta el fondo crema, el encabezado y el pie del documento."""
    canvas.saveState()
    canvas.setFillColor(CREAM)
    canvas.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, stroke=0, fill=1)
    page = canvas.getPageNumber()

    if page == 1:
        canvas.setFillColor(ESPRESSO)
        canvas.rect(
            0,
            PAGE_HEIGHT - 0.26 * cm,
            PAGE_WIDTH,
            0.26 * cm,
            stroke=0,
            fill=1,
        )
        canvas.setStrokeColor(LATTE)
        canvas.setLineWidth(1.2)
        canvas.circle(PAGE_WIDTH - 1.3 * cm, 1.75 * cm, 0.95 * cm)
        canvas.circle(PAGE_WIDTH - 1.3 * cm, 1.75 * cm, 0.58 * cm)
        canvas.setFillColor(MATCHA)
        canvas.circle(
            PAGE_WIDTH - 2.4 * cm,
            3.0 * cm,
            0.09 * cm,
            stroke=0,
            fill=1,
        )
    else:
        canvas.setFillColor(ESPRESSO)
        canvas.setFont(FONT_BOLD, 7.1)
        canvas.drawString(
            MARGIN_X,
            PAGE_HEIGHT - 1.08 * cm,
            "SISDIFUSOS · REPORTE DE ANÁLISIS",
        )
        canvas.setFillColor(MUTED)
        canvas.setFont(FONT, 6.7)
        canvas.drawRightString(
            PAGE_WIDTH - MARGIN_X,
            PAGE_HEIGHT - 1.08 * cm,
            "Guía práctica para la cafetería",
        )
        canvas.setStrokeColor(LATTE_SOFT)
        canvas.setLineWidth(0.55)
        canvas.line(
            MARGIN_X,
            PAGE_HEIGHT - 1.3 * cm,
            PAGE_WIDTH - MARGIN_X,
            PAGE_HEIGHT - 1.3 * cm,
        )

    canvas.setStrokeColor(LATTE_SOFT)
    canvas.setLineWidth(0.55)
    canvas.line(MARGIN_X, 1.22 * cm, PAGE_WIDTH - MARGIN_X, 1.22 * cm)
    canvas.setFillColor(MATCHA)
    canvas.circle(MARGIN_X + 3.0, 1.02 * cm, 0.055 * cm, stroke=0, fill=1)
    canvas.setFillColor(MUTED)
    canvas.setFont(FONT, 6.6)
    canvas.drawString(
        MARGIN_X + 0.28 * cm,
        0.89 * cm,
        f"TecNM | SisDifusos | Reporte didáctico | Página {page} | {AUTHOR}",
    )
    canvas.restoreState()


class _DidacticDocTemplate(BaseDocTemplate):
    """Documento A4 con la plantilla visual del reporte didáctico."""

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

# --------------------------------------------------------------------------- #
# Portada y secciones introductorias
# --------------------------------------------------------------------------- #
def _cover(metrics: dict) -> list:
    """Construye la portada con la paleta de la cafetería."""
    logo_tec = _asset_image(LOGO_TECNM, 5.0 * cm, 1.55 * cm)
    logo_pos = _asset_image(LOGO_MAESTRIA, 5.0 * cm, 1.55 * cm)
    logos = Table(
        [[logo_tec, logo_pos]],
        colWidths=[CONTENT_WIDTH / 2] * 2,
        hAlign="CENTER",
    )
    logos.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )

    meta = Table(
        [
            ["Preparado para", "Dueños y gerentes de cafetería"],
            ["Datos analizados", f"{metrics['n']:,} tickets de consumo"],
            ["Fecha del análisis", metrics["generado"]],
            ["Enfoque", "Decisiones prácticas, sin tecnicismos innecesarios"],
        ],
        colWidths=[4.2 * cm, CONTENT_WIDTH - 4.2 * cm],
        hAlign="CENTER",
    )
    meta.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WHITE),
                ("BOX", (0, 0), (-1, -1), 0.7, LATTE),
                ("INNERGRID", (0, 0), (-1, -1), 0.35, LATTE_SOFT),
                ("BACKGROUND", (0, 0), (0, -1), CREAM_DEEP),
                ("FONTNAME", (0, 0), (0, -1), FONT_BOLD),
                ("FONTNAME", (1, 0), (1, -1), FONT),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("TEXTCOLOR", (0, 0), (-1, -1), ESPRESSO),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )

    return [
        Spacer(1, 0.15 * cm),
        logos,
        Spacer(1, 1.4 * cm),
        Paragraph(
            "GUÍA PRÁCTICA PARA LA TOMA DE DECISIONES",
            STYLES["cover_kicker"],
        ),
        Paragraph(
            "Reporte de Análisis y Toma de Decisiones:<br/>"
            "<font color='#4CAF50'>El Arte de la Propina</font>",
            STYLES["cover_title"],
        ),
        Paragraph(
            "Qué dicen tus tickets sobre el servicio, el producto y las "
            "propinas. Una lectura sencilla de la lógica difusa para decidir "
            "mejor cada día.",
            STYLES["cover_subtitle"],
        ),
        Spacer(1, 0.45 * cm),
        meta,
        Spacer(1, 0.8 * cm),
        _callout(
            "Este reporte no es un examen de matemáticas",
            "Cada gráfica se traduce a una pregunta de negocio y a una acción "
            "concreta. Si una recomendación no aplica a tu cafetería, usa el "
            "dato como punto de partida para observar, medir y ajustar.",
        ),
        Spacer(1, 0.8 * cm),
        Paragraph(
            f"<b>{INSTITUTION}</b><br/>{SUBJECT} · {AUTHOR}<br/>{EMAIL}",
            STYLES["cover_meta"],
        ),
        Spacer(1, 0.35 * cm),
        Paragraph(
            "Documento complementario al reporte académico · Uso interno",
            ParagraphStyle(
                "SDDCoverFoot",
                parent=STYLES["cover_meta"],
                fontSize=7.4,
                textColor=MUTED,
            ),
        ),
        PageBreak(),
    ]

def _resumen_ejecutivo(metrics: dict) -> list:
    """Resume ticket, propinas y variable dominante en lenguaje de negocio."""
    if metrics["variable_clave"] == "servicio":
        variable_texto = (
            "el <b>servicio</b>: los tickets con mejor servicio se asocian con "
            f"hasta {metrics['impacto_servicio']:.1f} puntos porcentuales más "
            "de propina que los de servicio bajo. El producto aporta "
            f"{metrics['impacto_producto']:.1f} puntos en la misma comparación."
        )
    elif metrics["variable_clave"] == "producto":
        variable_texto = (
            "el <b>producto</b>: los tickets con mejor producto se asocian con "
            f"hasta {metrics['impacto_producto']:.1f} puntos porcentuales más "
            "de propina que los de producto bajo. El servicio aporta "
            f"{metrics['impacto_servicio']:.1f} puntos en la misma comparación."
        )
    else:
        variable_texto = (
            "hay un <b>equilibrio</b> entre producto y servicio: ambos explican "
            "la propina de forma parecida. Conviene cuidar los dos y evitar "
            "sacrificar uno para mejorar el otro."
        )

    if metrics["servicio"] < 5.0:
        lectura = (
            "La prioridad es el servicio. Un equipo bien capacitado puede "
            "mover la propina más rápido que un cambio de menú."
        )
    elif metrics["producto"] < 5.0:
        lectura = (
            "La prioridad es la consistencia del producto. Revisa molienda, "
            "temperatura, tiempos de extracción y disponibilidad de insumos."
        )
    elif metrics["mamdani"] >= 15.0:
        lectura = (
            "La operación ya está en zona de propina alta. El siguiente paso "
            "es documentar lo que funciona y replicarlo todos los días."
        )
    else:
        lectura = (
            "La operación está en zona media. Las mejoras pequeñas y constantes "
            "en producto y servicio tienen el mayor retorno."
        )

    answers = _styled_table(
        [
            ["Pregunta", "Respuesta con los datos actuales"],
            [
                "¿Cuál es el ticket promedio?",
                f"<b>Calidad promedio por ticket: "
                f"{metrics['calidad_ticket']:.1f}/10.</b> Producto "
                f"{metrics['producto']:.1f}/10 y servicio "
                f"{metrics['servicio']:.1f}/10. El sistema no guarda el monto "
                "monetario de la cuenta; por eso el ticket se expresa como "
                "calidad promedio.",
            ],
            [
                "¿Cuál es la propina promedio?",
                f"Mamdani: <b>{metrics['mamdani']:.1f}%</b> · Sugeno: "
                f"<b>{metrics['sugeno']:.1f}%</b> · Referencia simulada: "
                f"{metrics['real']:.1f}%. La diferencia entre motores es "
                f"{metrics['diferencia']:.1f} puntos porcentuales.",
            ],
            [
                "¿Qué variable pesa más?",
                f"Con los datos actuales pesa más {variable_texto}",
            ],
        ],
        [4.4 * cm, CONTENT_WIDTH - 4.4 * cm],
    )

    return [
        _h1("Resumen ejecutivo"),
        _body(
            "Esta es la lectura de bolsillo del análisis. Si solo tienes dos "
            "minutos, aquí están las tres respuestas que importan para operar "
            "la cafetería."
        ),
        _metric_grid(
            [
                (
                    f"{metrics['calidad_ticket']:.1f}/10",
                    "Calidad promedio por ticket",
                ),
                (f"{metrics['producto']:.1f}/10", "Producto promedio"),
                (f"{metrics['servicio']:.1f}/10", "Servicio promedio"),
                (f"{metrics['mamdani']:.1f}%", "Propina promedio Mamdani"),
                (f"{metrics['sugeno']:.1f}%", "Propina promedio Sugeno"),
                (f"{metrics['alta']:.0f}%", "Tickets con propina alta"),
            ],
            columns=3,
        ),
        Spacer(1, 0.35 * cm),
        _h2("Las tres respuestas"),
        answers,
        Spacer(1, 0.35 * cm),
        _callout("Lectura de negocio", lectura),
        Spacer(1, 0.3 * cm),
        _h2("Cómo usar este documento"),
        *_bullets(
            [
                "Lee primero esta página y el glosario; no necesitas más "
                "contexto técnico para empezar.",
                "Cada ficha muestra una gráfica, su significado y una caja de "
                "decisiones con acciones concretas.",
                "Cierra con el plan de acción: cinco decisiones ordenadas por "
                "prioridad y justificadas con los datos.",
            ]
        ),
        PageBreak(),
    ]

def _glosario() -> list:
    """Explica los seis conceptos difusos que aparecen en el documento."""
    glossary = _styled_table(
        [
            ["Símbolo o término", "Qué significa", "Cómo lo puedes leer"],
            [
                "<b>μ(x)</b>",
                "Grado de pertenencia: qué tan \"excelente\" o \"malo\" es un "
                "valor dentro de una categoría, en una escala de 0 a 1.",
                "0 significa \"no pertenece\"; 1 significa \"pertenece por "
                "completo\". Un 0.6 es una pertenencia media.",
            ],
            [
                "<b>AND (min)</b>",
                "Operador que combina dos condiciones y exige que ambas se "
                "cumplan al mismo tiempo.",
                "En una regla \"producto excelente Y servicio excelente\", el "
                "sistema toma el menor grado de las dos condiciones.",
            ],
            [
                "<b>Mamdani</b>",
                "Método de inferencia que recorta áreas difusas y calcula su "
                "centroide para obtener un valor final.",
                "Es el método \"artesanal\": más intuitivo, usa áreas y produce "
                "una propina suavizada.",
            ],
            [
                "<b>Sugeno (TSK)</b>",
                "Método de inferencia que usa fórmulas matemáticas en la "
                "consecuencia de cada regla.",
                "Es el método \"de calculadora\": más directo y rápido; suele "
                "parecerse a Mamdani, pero no siempre igual.",
            ],
            [
                "<b>FCM</b>",
                "Fuzzy C-Means: algoritmo que agrupa tickets parecidos aunque "
                "no pertenezcan por completo a un solo grupo.",
                "Sirve para descubrir perfiles de cliente, por ejemplo "
                "\"exigentes\", \"satisfechos\" o \"en riesgo\".",
            ],
            [
                "<b>FPC</b>",
                "Fuzzy Partition Coefficient: qué tan claros y separados están "
                "los grupos encontrados, de 0 a 1.",
                "Mientras más alto, más nítidos son los grupos. Un FPC bajo "
                "indica perfiles que se mezclan.",
            ],
        ],
        [3.1 * cm, 6.3 * cm, CONTENT_WIDTH - 9.4 * cm],
    )

    return [
        _h1("Glosario y simbología"),
        _body(
            "No necesitas memorizar fórmulas. Estas seis ideas son suficientes "
            "para entender las fichas y tomar decisiones con confianza."
        ),
        glossary,
        Spacer(1, 0.4 * cm),
        _callout(
            "La idea en una frase",
            "La lógica difusa no divide el mundo en blanco y negro: reconoce "
            "zonas grises. Por eso puede decir que un servicio de 6.8 es "
            "\"regular tirando a excelente\" en lugar de encasillarlo con un "
            "corte brusco.",
        ),
        Spacer(1, 0.35 * cm),
        _h2("Tres términos de negocio que también aparecen"),
        *_bullets(
            [
                "<b>Propina alta:</b> el motor sugiere 15% o más.",
                "<b>Propina media:</b> el motor sugiere entre 10% y 15%.",
                "<b>Propina baja:</b> el motor sugiere menos de 10%.",
            ]
        ),
        PageBreak(),
    ]

def _como_leer() -> list:
    """Explica la estructura de las cinco fichas y el semáforo de prioridad."""
    mapa = _styled_table(
        [
            ["Ficha", "Pregunta que responde", "Decisión que habilita"],
            [
                "1 · Membresías",
                "¿Cómo traduce el sistema \"malo\", \"regular\" y \"excelente\"?",
                "Dónde conviene invertir primero: producto o servicio.",
            ],
            [
                "2 · Relación difusa",
                "¿Qué combinación de producto y servicio activa cada regla?",
                "Qué zona de la operación está generando la propina actual.",
            ],
            [
                "3 · Mamdani vs Sugeno",
                "¿Cuánto se repite cada nivel de propina y qué método es más "
                "estable?",
                "Qué tan confiable es la recomendación del sistema.",
            ],
            [
                "4 · Clusters FCM",
                "¿Qué perfiles de ticket existen en la cafetería?",
                "A qué grupo conviene dirigir una acción o promoción.",
            ],
            [
                "5 · Curva FPC",
                "¿Cuántos grupos describen mejor a los clientes?",
                "Si conviene segmentar o mantener una sola estrategia.",
            ],
        ],
        [3.7 * cm, 7.1 * cm, CONTENT_WIDTH - 10.8 * cm],
    )

    semaforo = Table(
        [
            [
                Paragraph("<b>ALTA</b>", STYLES["table_cell_center"]),
                Paragraph(
                    "Afecta directamente la propina o la experiencia. "
                    "Atender esta semana.",
                    STYLES["table_cell"],
                ),
            ],
            [
                Paragraph("<b>MEDIA</b>", STYLES["table_cell_center"]),
                Paragraph(
                    "Mejora el resultado, pero puede esperar al siguiente "
                    "ciclo de revisión.",
                    STYLES["table_cell"],
                ),
            ],
            [
                Paragraph("<b>BAJA</b>", STYLES["table_cell_center"]),
                Paragraph(
                    "Acción de mantenimiento o documentación. No es urgente.",
                    STYLES["table_cell"],
                ),
            ],
        ],
        colWidths=[2.6 * cm, CONTENT_WIDTH - 2.6 * cm],
    )
    semaforo.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#FFCDD2")),
                ("BACKGROUND", (0, 1), (0, 1), colors.HexColor("#FFE0B2")),
                ("BACKGROUND", (0, 2), (0, 2), colors.HexColor("#C8E6C9")),
                ("BACKGROUND", (1, 0), (1, -1), WHITE),
                ("GRID", (0, 0), (-1, -1), 0.35, LATTE_SOFT),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )

    return [
        _h1("Cómo leer las fichas de análisis"),
        _body(
            "Cada ficha tiene cuatro bloques: la gráfica, qué muestra, qué "
            "significa para tu cafetería y una caja de decisiones. Las fichas "
            "están ordenadas de la base técnica a la acción de negocio."
        ),
        _h2("Mapa del documento"),
        mapa,
        Spacer(1, 0.35 * cm),
        _h2("Anatomía de una ficha"),
        *_bullets(
            [
                "<b>Gráfica:</b> la evidencia visual del análisis.",
                "<b>¿Qué muestra?:</b> una explicación técnica corta, sin "
                "fórmulas innecesarias.",
                "<b>¿Qué significa?:</b> la traducción a la operación diaria "
                "con tus promedios reales.",
                "<b>Caja de decisiones:</b> acciones concretas para esta "
                "semana, no teoría.",
            ]
        ),
        Spacer(1, 0.25 * cm),
        _h2("Semáforo de prioridad"),
        semaforo,
        Spacer(1, 0.35 * cm),
        _callout(
            "Regla de lectura",
            "Una acción no se elige porque la gráfica se vea bonita, sino "
            "porque el dato muestra una brecha. Si el indicador ya es alto, la "
            "decisión correcta puede ser mantener y documentar, no cambiar.",
        ),
        PageBreak(),
    ]

# --------------------------------------------------------------------------- #
# Fichas de análisis
# --------------------------------------------------------------------------- #
def _ficha_membresias(df: pd.DataFrame, metrics: dict) -> list:
    """Ficha 1: funciones de membresía y zonas de transición."""
    figura = fl.plot_memberships()
    producto = metrics["producto"]
    servicio = metrics["servicio"]
    etiqueta_producto = _quality_label(producto)
    etiqueta_servicio = _quality_label(servicio)
    recomendaciones = []

    if servicio < 5.0:
        recomendaciones.append(
            "Capacita al personal en atención al cliente: saludo, escucha, "
            "tiempo de respuesta y despedida. Es la palanca más directa."
        )
    elif servicio < 8.0:
        recomendaciones.append(
            "Refuerza los momentos de contacto en hora pico; el servicio está "
            "en zona regular y todavía tiene margen de mejora."
        )
    else:
        recomendaciones.append(
            "Mantén la hospitalidad y reconoce al equipo: el servicio ya está "
            "en zona excelente; documenta qué hacen bien."
        )

    if producto < 5.0:
        recomendaciones.append(
            "Revisa la máquina de espresso, la molienda y la temperatura del "
            "agua antes de cambiar el menú."
        )
    elif producto < 8.0:
        recomendaciones.append(
            "Estandariza la receta y prueba una taza por turno para reducir la "
            "variación entre baristas."
        )
    else:
        recomendaciones.append(
            "Conserva proveedores y fichas técnicas; el producto ya es un "
            "diferenciador y conviene protegerlo."
        )

    if metrics["mamdani"] < 10.0:
        recomendaciones.append(
            "No agregues descuentos todavía: primero sube la calidad percibida "
            "y luego mide si la propina se mueve."
        )
    elif metrics["mamdani"] < 15.0:
        recomendaciones.append(
            "Prueba una meta semanal de propina media-alta y compártela con el "
            "equipo sin presionar al cliente."
        )
    else:
        recomendaciones.append(
            "Usa la propina alta como indicador de experiencia y no como "
            "objetivo aislado; cuida que el servicio siga siendo auténtico."
        )

    return [
        _h1("Ficha 1 · Funciones de membresía"),
        _h2("¿Qué muestra esta gráfica?"),
        _body(
            "Cada curva indica qué tanto un valor de calidad pertenece a "
            "\"Mala\", \"Regular\" o \"Excelente\". Las tres curvas se "
            "traslapan a propósito: ahí está la lógica difusa."
        ),
        *_bullets(
            [
                "El eje horizontal es la calificación de 0 a 10; el vertical es "
                "μ(x), el grado de pertenencia de 0 a 1.",
                "Una calidad de 5 puede ser 50% regular y 30% excelente; no "
                "está obligada a elegir una sola etiqueta.",
                "Las funciones de propina usan la misma idea: baja, media y "
                "alta también tienen zonas de transición.",
            ]
        ),
        *_figure_block(
            figura,
            "Figura 1. Funciones de membresía de producto, servicio y propina. "
            "El traslape entre curvas es lo que permite recomendaciones "
            "graduales.",
            width=11.0 * cm,
        ),
        _callout(
            "Cómo leerla en diez segundos",
            "Busca la etiqueta donde la línea está más alta. Si el valor cae "
            "entre dos curvas, el sistema combina ambas; no hay un corte "
            "brusco.",
        ),
        PageBreak(),
        _h2("¿Qué significa para tu cafetería?"),
        _body(
            f"Con los datos actuales, el ticket promedio tiene producto "
            f"<b>{producto:.1f}/10 ({etiqueta_producto})</b> y servicio "
            f"<b>{servicio:.1f}/10 ({etiqueta_servicio})</b>. El motor Mamdani "
            f"estima una propina de <b>{metrics['mamdani']:.1f}%</b> y Sugeno "
            f"de <b>{metrics['sugeno']:.1f}%</b>."
        ),
        _body(
            "La lectura de negocio es directa: si tu producto es excelente pero "
            "tu servicio es regular, la propina se queda en una zona media. La "
            "calidad técnica de la taza no compensa por completo una experiencia "
            "fría o lenta."
        ),
        _styled_table(
            [
                ["Indicador", "Valor actual", "Zona"],
                [
                    "Producto",
                    f"{producto:.2f}/10",
                    etiqueta_producto.capitalize(),
                ],
                [
                    "Servicio",
                    f"{servicio:.2f}/10",
                    etiqueta_servicio.capitalize(),
                ],
                [
                    "Propina Mamdani / Sugeno",
                    f"{metrics['mamdani']:.1f}% / {metrics['sugeno']:.1f}%",
                    _tip_label(metrics["mamdani"]).capitalize(),
                ],
            ],
            [5.4 * cm, 4.5 * cm, CONTENT_WIDTH - 9.9 * cm],
            center_columns=(1, 2),
        ),
        Spacer(1, 0.3 * cm),
        _h2("La decisión"),
        _decision_box(recomendaciones),
        Spacer(1, 0.3 * cm),
        _callout(
            "Ojo con el promedio",
            "Un promedio de 7 no significa que todos los tickets estén en 7. "
            "Revisa la dispersión: una cafetería puede tener clientes muy "
            "satisfechos y otros muy insatisfechos al mismo tiempo.",
        ),
        PageBreak(),
    ]

def _ficha_relacion(df: pd.DataFrame, metrics: dict) -> list:
    """Ficha 2: mapa de activación de la regla más representativa."""
    index, regla = _dominant_rule(df)
    producto_etiq, servicio_etiq, consecuencia = regla
    figura = fl.plot_fuzzy_relation_heatmap(index)
    recomendaciones = []

    if servicio_etiq == "Malo":
        recomendaciones.append(
            "Capacita al personal en atención al cliente y mide tiempos de "
            "espera; la regla muestra que el servicio está frenando la propina."
        )
    elif servicio_etiq == "Regular":
        recomendaciones.append(
            "Define un guion breve de atención para los momentos clave: "
            "bienvenida, recomendación y despedida."
        )
    else:
        recomendaciones.append(
            "Documenta las prácticas del equipo que hoy producen un servicio "
            "excelente y conviértelas en estándar."
        )

    if producto_etiq == "Mala":
        recomendaciones.append(
            "Revisa insumos, calibración de la máquina y temperatura de la "
            "leche; el producto está en zona baja."
        )
    elif producto_etiq == "Regular":
        recomendaciones.append(
            "Haz una cata interna por turno y ajusta la receta hasta que la "
            "taza sea consistente, no solo buena un día."
        )
    else:
        recomendaciones.append(
            "Protege la calidad del producto con fichas técnicas y proveedores "
            "estables; es tu principal argumento de valor."
        )

    if consecuencia == "Baja":
        recomendaciones.append(
            "No presiones al cliente con la propina. Mejora la experiencia y "
            "vuelve a medir en dos semanas."
        )
    elif consecuencia == "Media":
        recomendaciones.append(
            "Trabaja la experiencia completa: la combinación actual ya llega a "
            "propina media, pero todavía hay espacio para subir."
        )
    else:
        recomendaciones.append(
            "Mantén el nivel y evita descuidar un solo detalle; la propina alta "
            "se sostiene con consistencia."
        )

    return [
        _h1("Ficha 2 · Matriz de relación difusa"),
        _h2("¿Qué muestra esta gráfica?"),
        _body(
            "El mapa muestra la intensidad con la que se activa una regla "
            "cuando el producto y el servicio toman distintos valores. Las "
            "zonas más oscuras indican mayor activación."
        ),
        *_bullets(
            [
                "El eje horizontal representa el servicio y el vertical el "
                "producto.",
                "La regla seleccionada es la que mejor representa el ticket "
                "promedio de tu cafetería.",
                "No es una foto del pasado: es un mapa de lo que el sistema "
                "haría con cada combinación posible.",
            ]
        ),
        *_figure_block(
            figura,
            f"Figura 2. Activación de la regla R{index + 1}: SI producto es "
            f"{producto_etiq} Y servicio es {servicio_etiq} ENTONCES propina "
            f"{consecuencia.lower()}.",
            width=15.5 * cm,
        ),
        _callout(
            "Cómo leerla en diez segundos",
            "Ubica tu producto promedio en el eje vertical y tu servicio "
            "promedio en el horizontal. El color del cruce te dice qué tan "
            "fuerte se activa la regla.",
        ),
        PageBreak(),
        _h2("¿Qué significa para tu cafetería?"),
        _body(
            f"El ticket promedio cae en la regla <b>R{index + 1}</b>: "
            f"<b>SI</b> producto es {producto_etiq} <b>Y</b> servicio es "
            f"{servicio_etiq} <b>ENTONCES</b> propina {consecuencia.lower()}. "
            f"Con los datos actuales, esa combinación produce una propina "
            f"promedio Mamdani de <b>{metrics['mamdani']:.1f}%</b> y Sugeno de "
            f"<b>{metrics['sugeno']:.1f}%</b>."
        ),
        _body(
            "La consecuencia no es un castigo ni un premio: es una descripción "
            "de lo que el sistema espera con esa calidad. Si la combinación es "
            "buena, la decisión es protegerla; si es débil, la decisión es "
            "intervenir el factor que la está limitando."
        ),
        _styled_table(
            [
                ["Regla representativa", "Antecedente", "Consecuencia"],
                [
                    f"R{index + 1}",
                    f"Producto {producto_etiq} + servicio {servicio_etiq}",
                    f"Propina {consecuencia.lower()} "
                    f"({metrics['mamdani']:.1f}% Mamdani)",
                ],
            ],
            [4.0 * cm, 7.1 * cm, CONTENT_WIDTH - 11.1 * cm],
            center_columns=(0, 2),
        ),
        Spacer(1, 0.3 * cm),
        _h2("La decisión"),
        _decision_box(recomendaciones),
        Spacer(1, 0.3 * cm),
        _callout(
            "Una regla no es una sentencia",
            "El sistema evalúa nueve reglas al mismo tiempo y combina sus "
            "resultados. Esta ficha aísla la más representativa para explicar "
            "la lógica, no para reducir tu operación a una sola frase.",
        ),
        PageBreak(),
    ]

def _ficha_comparacion(df: pd.DataFrame, metrics: dict) -> list:
    """Ficha 3: comparación de las distribuciones Mamdani y Sugeno."""
    figura = _plot_tip_histogram(df)
    recomendaciones = []

    if metrics["diferencia"] >= 2.0:
        recomendaciones.append(
            "Revisa la configuración de las consecuencias Sugeno: los motores "
            "difieren más de dos puntos y conviene entender por qué antes de "
            "usar uno como único referente."
        )
    elif metrics["diferencia"] >= 1.0:
        recomendaciones.append(
            "La diferencia entre motores es razonable; documenta cuál usarás "
            "para fijar metas y no cambies de método a mitad del periodo."
        )
    else:
        recomendaciones.append(
            "Mamdani y Sugeno coinciden: puedes usar Sugeno para cálculos "
            "rápidos y Mamdani para explicar la lógica al equipo."
        )

    if metrics["alta"] < 25.0:
        recomendaciones.append(
            "Solo una cuarta parte de los tickets llega a propina alta. Enfoca "
            "el esfuerzo en servicio y consistencia antes de buscar más volumen."
        )
    elif metrics["alta"] < 50.0:
        recomendaciones.append(
            "La propina alta ya es frecuente, pero no es la norma. Replica las "
            "prácticas de los turnos con mejor resultado."
        )
    else:
        recomendaciones.append(
            "La propina alta es la norma. Protege la experiencia y evita que "
            "las mejoras de costo deterioren el servicio."
        )

    if metrics["baja"] >= 30.0:
        recomendaciones.append(
            f"El {metrics['baja']:.0f}% de los tickets queda en propina baja. "
            "Analiza esos casos por turno y por barista para encontrar el "
            "patrón."
        )
    else:
        recomendaciones.append(
            "La proporción de propina baja es controlada; mantén el monitoreo "
            "semanal para detectar cambios a tiempo."
        )

    return [
        _h1("Ficha 3 · Mamdani vs Sugeno"),
        _h2("¿Qué muestra esta gráfica?"),
        _body(
            "El histograma compara cómo se reparten las propinas sugeridas por "
            "los dos motores. Las barras verdes son Mamdani y la línea espresso "
            "es Sugeno; las líneas verticales marcan sus promedios."
        ),
        *_bullets(
            [
                "El eje horizontal es la propina sugerida y el vertical la "
                "cantidad de tickets.",
                "Si las dos distribuciones se parecen, los métodos cuentan una "
                "historia consistente.",
                "Si una se corre a la derecha, ese motor es más generoso con la "
                "misma calidad.",
            ]
        ),
        *_figure_block(
            figura,
            "Figura 3. Distribución de propinas: Mamdani (área verde) frente a "
            "Sugeno (línea espresso). Los promedios se muestran con líneas "
            "verticales.",
            width=15.8 * cm,
        ),
        _callout(
            "Cómo leerla en diez segundos",
            "Mira dónde está el grueso de las barras y dónde caen las líneas de "
            "promedio. Una diferencia menor a un punto porcentual indica "
            "acuerdo práctico entre métodos.",
        ),
        PageBreak(),
        _h2("¿Qué significa para tu cafetería?"),
        _body(
            f"En tus datos, Mamdani promedia <b>{metrics['mamdani']:.1f}%</b> y "
            f"Sugeno <b>{metrics['sugeno']:.1f}%</b>. La diferencia es de "
            f"<b>{metrics['diferencia']:.1f} puntos porcentuales</b>. "
            f"El {metrics['alta']:.0f}% de los tickets alcanza propina alta y "
            f"el {metrics['baja']:.0f}% se queda en propina baja."
        ),
        _body(
            "Para el negocio, esto responde una pregunta muy concreta: ¿puedo "
            "confiar en la recomendación? Si ambos métodos se parecen, la "
            "respuesta es sí. Si se separan, el sistema te está pidiendo revisar "
            "supuestos antes de convertirlo en meta del equipo."
        ),
        _styled_table(
            [
                ["Métrica", "Mamdani", "Sugeno", "Lectura"],
                [
                    "Propina promedio",
                    f"{metrics['mamdani']:.1f}%",
                    f"{metrics['sugeno']:.1f}%",
                    f"Diferencia {metrics['diferencia']:.1f} pp",
                ],
                [
                    "Desviación estándar",
                    f"{metrics['std_mamdani']:.1f}",
                    f"{metrics['std_sugeno']:.1f}",
                    "Dispersión de los tickets",
                ],
                [
                    "Tickets con propina alta",
                    f"{metrics['alta']:.0f}%",
                    f"{metrics['alta']:.0f}%",
                    "Meta: conservar o aumentar",
                ],
            ],
            [4.9 * cm, 3.0 * cm, 3.0 * cm, CONTENT_WIDTH - 10.9 * cm],
            center_columns=(1, 2),
        ),
        Spacer(1, 0.3 * cm),
        _h2("La decisión"),
        _decision_box(recomendaciones),
        Spacer(1, 0.3 * cm),
        _callout(
            "Cómo usar los dos motores",
            "Mamdani es mejor para explicar y comunicar; Sugeno es mejor para "
            "calcular rápido. No necesitas elegir uno para siempre: usa cada "
            "uno para lo que hace mejor.",
        ),
        PageBreak(),
    ]

def _run_fcm(df: pd.DataFrame):
    """Ejecuta FCM una sola vez y devuelve figura, resumen y FPC."""
    figura, clustered, fpc = fc.apply_fcm(df, n_clusters=3, m=2.0)
    if figura is None or clustered is None:
        return None, pd.DataFrame(), 0.0
    resumen = fc.get_cluster_summary(clustered)
    return figura, resumen, float(fpc)


def _placeholder_figure(message: str) -> plt.Figure:
    """Crea una figura de respaldo cuando no hay datos para una gráfica."""
    fig, ax = plt.subplots(figsize=(8.4, 6.2))
    ax.text(
        0.5,
        0.5,
        message,
        ha="center",
        va="center",
        transform=ax.transAxes,
        fontsize=12,
        color="#3E2723",
        wrap=True,
    )
    ax.set_xticks([])
    ax.set_yticks([])
    _style_axes(fig, ax)
    fig.tight_layout()
    return fig


def _ficha_clusters(
    figura,
    resumen: pd.DataFrame,
    fpc: float,
    metrics: dict,
) -> list:
    """Ficha 4: perfiles de ticket encontrados con Fuzzy C-Means."""
    if figura is None:
        figura = _placeholder_figure(
            "No hay suficientes tickets para ejecutar FCM con tres grupos."
        )

    if resumen.empty:
        recomendaciones = [
            "Reúne al menos tres tickets con calidades válidas para activar "
            "la segmentación difusa.",
            "Mientras tanto, usa el resumen ejecutivo y la ficha de membresías "
            "para tomar decisiones.",
            "Evita etiquetar clientes con un solo ticket; espera a tener "
            "suficiente información.",
        ]
        tabla_clusters = _styled_table(
            [
                ["Clúster", "Tickets", "Producto", "Servicio", "Propina"],
                ["Sin datos", "0", "—", "—", "—"],
            ],
            [
                3.2 * cm,
                2.8 * cm,
                3.3 * cm,
                3.3 * cm,
                CONTENT_WIDTH - 12.6 * cm,
            ],
            center_columns=(0, 1, 2, 3, 4),
        )
        texto_grupos = (
            "No fue posible construir grupos estables con los datos actuales. "
            "Esto suele ocurrir cuando hay muy pocos tickets o casi todos "
            "tienen la misma calidad."
        )
    else:
        mayor = resumen.loc[resumen["Cantidad_Tickets"].idxmax()]
        mejor = resumen.loc[resumen["Promedio_Propina_Mamdani"].idxmax()]
        menor = resumen.loc[resumen["Promedio_Propina_Mamdani"].idxmin()]
        total = max(int(resumen["Cantidad_Tickets"].sum()), 1)
        porcentaje_mayor = int(mayor["Cantidad_Tickets"]) / total * 100.0

        texto_grupos = (
            f"El grupo más numeroso es <b>C{int(mayor['Cluster_Asignado'])}</b>, "
            f"con {int(mayor['Cantidad_Tickets'])} tickets "
            f"({porcentaje_mayor:.0f}% del total). El grupo con mejor propina "
            f"es <b>C{int(mejor['Cluster_Asignado'])}</b> "
            f"({mejor['Promedio_Propina_Mamdani']:.1f}%), mientras que "
            f"<b>C{int(menor['Cluster_Asignado'])}</b> es la mayor oportunidad "
            f"de mejora ({menor['Promedio_Propina_Mamdani']:.1f}%)."
        )

        recomendaciones = []
        servicio_menor = float(menor["Promedio_Calidad_Servicio"])
        producto_menor = float(menor["Promedio_Calidad_Producto"])
        if servicio_menor < 5.0:
            recomendaciones.append(
                f"El clúster C{int(menor['Cluster_Asignado'])} tiene servicio "
                f"de {servicio_menor:.1f}/10: prioriza capacitación y tiempos "
                "de atención en ese perfil."
            )
        elif servicio_menor < 8.0:
            recomendaciones.append(
                f"El clúster C{int(menor['Cluster_Asignado'])} tiene servicio "
                f"de {servicio_menor:.1f}/10: refuerza el guion de atención y "
                "mide la satisfacción al cierre."
            )
        else:
            recomendaciones.append(
                f"El clúster C{int(menor['Cluster_Asignado'])} ya tiene buen "
                "servicio; revisa si el producto o el ticket promedio explican "
                "su propina más baja."
            )

        if producto_menor < 5.0:
            recomendaciones.append(
                f"El producto del clúster C{int(menor['Cluster_Asignado'])} "
                f"está en {producto_menor:.1f}/10: agenda una revisión técnica "
                "de espresso, molienda y leche."
            )
        elif producto_menor < 8.0:
            recomendaciones.append(
                "Estandariza la receta para el grupo con menor producto y "
                "compara una taza por turno durante una semana."
            )
        else:
            recomendaciones.append(
                "El producto del grupo más débil sigue siendo bueno; la brecha "
                "está en la experiencia, no en la cocina."
            )

        if porcentaje_mayor >= 60.0:
            recomendaciones.append(
                f"El {porcentaje_mayor:.0f}% de los tickets se concentra en un "
                "solo perfil. Diversifica la oferta sin perder ese núcleo."
            )
        else:
            recomendaciones.append(
                "Los perfiles están repartidos: evita una promoción única y "
                "segmenta el mensaje por tipo de cliente."
            )

        tabla_clusters = _styled_table(
            [
                ["Clúster", "Tickets", "Producto", "Servicio", "Propina"],
                *[
                    [
                        f"C{int(row['Cluster_Asignado'])}",
                        f"{int(row['Cantidad_Tickets'])}",
                        f"{row['Promedio_Calidad_Producto']:.1f}",
                        f"{row['Promedio_Calidad_Servicio']:.1f}",
                        f"{row['Promedio_Propina_Mamdani']:.1f}%",
                    ]
                    for _, row in resumen.iterrows()
                ],
            ],
            [
                3.2 * cm,
                2.8 * cm,
                3.3 * cm,
                3.3 * cm,
                CONTENT_WIDTH - 12.6 * cm,
            ],
            center_columns=(0, 1, 2, 3, 4),
        )

    if fpc >= 0.70:
        lectura_fpc = (
            f"El FPC es {fpc:.3f}: los grupos están bien separados y se pueden "
            "usar para diseñar acciones diferenciadas."
        )
    elif fpc >= 0.50:
        lectura_fpc = (
            f"El FPC es {fpc:.3f}: los grupos son razonables, pero comparten "
            "fronteras. Úsalos como guía, no como etiqueta rígida."
        )
    else:
        lectura_fpc = (
            f"El FPC es {fpc:.3f}: los grupos se mezclan. No conviene tomar "
            "decisiones radicales con esta segmentación todavía."
        )

    return [
        _h1("Ficha 4 · Clústeres FCM"),
        _h2("¿Qué muestra esta gráfica?"),
        _body(
            "Cada punto es un ticket ubicado según su producto y su servicio. "
            "Los colores agrupan tickets parecidos y las X marcan los centroides "
            "de cada grupo."
        ),
        *_bullets(
            [
                "FCM permite que un ticket pertenezca parcialmente a más de un "
                "grupo; no fuerza fronteras perfectas.",
                "Los centroides son el \"ticket típico\" de cada perfil.",
                "El FPC resume qué tan nítidos son esos grupos, de 0 a 1.",
            ]
        ),
        *_figure_block(
            figura,
            f"Figura 4. Clústeres difusos de tickets (c = 3). FPC = {fpc:.3f}. "
            "Los centroides indican el producto y servicio promedio de cada "
            "perfil.",
            width=15.4 * cm,
        ),
        _callout(
            "Cómo leerla en diez segundos",
            "Busca la X de cada color y observa alrededor: tickets muy juntos "
            "forman un perfil claro; puntos dispersos indican un grupo menos "
            "definido.",
        ),
        PageBreak(),
        _h2("¿Qué significa para tu cafetería?"),
        _body(texto_grupos),
        _body(lectura_fpc),
        tabla_clusters,
        Spacer(1, 0.3 * cm),
        _h2("La decisión"),
        _decision_box(recomendaciones),
        Spacer(1, 0.3 * cm),
        _callout(
            "Segmentar no es etiquetar personas",
            "Un clúster es una herramienta de análisis, no un juicio sobre el "
            "cliente. Úsalo para adaptar la experiencia y priorizar recursos, "
            "nunca para negar servicio.",
        ),
        PageBreak(),
    ]

def _fpc_analysis(df: pd.DataFrame) -> tuple[plt.Figure, list]:
    """Genera la curva FPC y extrae sus valores para la narrativa."""
    figura = fc.plot_fpc_vs_clusters(df, max_clusters=6)
    valores = []
    for line in figura.axes[0].lines:
        equis = [
            int(round(float(value))) for value in line.get_xdata()
        ]
        yes = [float(value) for value in line.get_ydata()]
        if len(equis) == len(yes) and equis:
            valores = list(zip(equis, yes))
            break
    return figura, valores


def _ficha_fpc(figura, valores: list, fpc_3: float, metrics: dict) -> list:
    """Ficha 5: curva del coeficiente de partición difusa."""
    if valores:
        mejor_c, mejor_fpc = max(valores, key=lambda item: item[1])
        actual = next((fpc for c, fpc in valores if c == 3), fpc_3)
        tabla_datos = _styled_table(
            [
                ["Número de grupos (c)", "FPC", "Lectura"],
                *[
                    [
                        f"{c}",
                        f"{fpc:.3f}",
                        "Mejor separación" if c == mejor_c else "Alternativa",
                    ]
                    for c, fpc in valores
                ],
            ],
            [4.2 * cm, 3.3 * cm, CONTENT_WIDTH - 7.5 * cm],
            center_columns=(0, 1, 2),
        )
        resumen_curva = (
            f"El FPC más alto es <b>{mejor_fpc:.3f}</b> con "
            f"<b>c = {mejor_c} grupos</b>. Con los tres grupos que usa la "
            f"aplicación, el FPC es <b>{actual:.3f}</b>."
        )
    else:
        mejor_c = None
        mejor_fpc = 0.0
        actual = fpc_3
        tabla_datos = _styled_table(
            [
                ["Número de grupos (c)", "FPC", "Lectura"],
                ["Sin datos", "—", "No hay suficientes tickets"],
            ],
            [4.2 * cm, 3.3 * cm, CONTENT_WIDTH - 7.5 * cm],
            center_columns=(0, 1, 2),
        )
        resumen_curva = (
            "No hay suficientes tickets para calcular una curva FPC estable. "
            "La lectura de esta ficha queda pendiente hasta ampliar la muestra."
        )

    recomendaciones = []
    if actual >= 0.70:
        recomendaciones.append(
            "La partición con tres grupos es clara. Úsala para segmentar "
            "acciones y comunicar perfiles al equipo."
        )
    elif actual >= 0.50:
        recomendaciones.append(
            "La partición es aceptable, pero con fronteras difusas. No bases "
            "decisiones individuales en el clúster; úsalo para tendencias."
        )
    else:
        recomendaciones.append(
            "La partición se mezcla. Antes de segmentar, revisa la calidad de "
            "los datos o espera a reunir más tickets."
        )

    if mejor_c is not None and mejor_c != 3:
        recomendaciones.append(
            f"Prueba un análisis exploratorio con c = {mejor_c}, que maximiza "
            "el FPC, y compara si los grupos tienen sentido para el negocio."
        )
    elif mejor_c == 3:
        recomendaciones.append(
            "Tres grupos es una elección defendible: coincide con el mayor FPC "
            "y con la configuración que ya usa la aplicación."
        )

    if metrics["n"] < 100:
        recomendaciones.append(
            f"La muestra es de {metrics['n']} tickets. Amplíala antes de "
            "convertir los grupos en políticas permanentes."
        )
    else:
        recomendaciones.append(
            f"Con {metrics['n']:,} tickets, repite la curva cada mes para "
            "detectar si los perfiles están cambiando."
        )

    return [
        _h1("Ficha 5 · Curva FPC"),
        _h2("¿Qué muestra esta gráfica?"),
        _body(
            "La curva prueba distintos números de grupos y mide el FPC. El "
            "punto dorado marca la cantidad de grupos con la separación más "
            "nítida."
        ),
        *_bullets(
            [
                "El eje horizontal es el número de grupos; el vertical, el FPC "
                "de 0 a 1.",
                "Un FPC alto indica grupos compactos y separados; uno bajo, "
                "perfiles que se mezclan.",
                "Más grupos no siempre es mejor: la curva ayuda a evitar una "
                "segmentación artificial.",
            ]
        ),
        *_figure_block(
            figura,
            "Figura 5. FPC para distintos números de clústeres. El punto dorado "
            "señala el mayor coeficiente de partición difusa.",
            width=15.5 * cm,
        ),
        _callout(
            "Cómo leerla en diez segundos",
            "Busca el punto más alto. Si el máximo está en c = 2 o c = 3 y el "
            "valor supera 0.6, la segmentación es razonable para tomar "
            "decisiones.",
        ),
        PageBreak(),
        _h2("¿Qué significa para tu cafetería?"),
        _body(resumen_curva),
        _body(
            "El FPC no dice si un grupo es \"bueno\" o \"malo\"; dice si los "
            "tickets se parecen lo suficiente dentro de cada grupo. Para el "
            "negocio, es una señal de confianza: si el FPC es bajo, conviene "
            "segmentar con prudencia y seguir observando."
        ),
        tabla_datos,
        Spacer(1, 0.3 * cm),
        _h2("La decisión"),
        _decision_box(recomendaciones),
        Spacer(1, 0.3 * cm),
        _callout(
            "El mejor número de grupos no siempre es el más grande",
            "Agregar grupos puede hacer que la descripción se vea más rica, "
            "pero también más frágil. La decisión correcta es la que puedes "
            "explicar, medir y sostener con el equipo.",
        ),
        PageBreak(),
    ]

# --------------------------------------------------------------------------- #
# Plan de acción y cierre
# --------------------------------------------------------------------------- #
def _priority_quality(value: float) -> str:
    """Asigna prioridad según una calidad promedio de 0 a 10."""
    if value < 5.0:
        return "ALTA"
    if value < 7.5:
        return "MEDIA"
    return "BAJA"


def _plan_accion(metrics: dict, resumen: pd.DataFrame, fpc3: float) -> list:
    """Construye las cinco decisiones finales y su justificación."""
    filas = []
    prioridades = []

    if metrics["servicio"] < 5.0:
        decision = "Capacitar al equipo en atención al cliente"
        justificacion = (
            f"El servicio promedio es {metrics['servicio']:.1f}/10. Los tickets "
            f"con mejor servicio reciben hasta {metrics['impacto_servicio']:.1f} "
            "puntos porcentuales más de propina."
        )
    elif metrics["servicio"] < 8.0:
        decision = "Reforzar el guion de atención y los tiempos de espera"
        justificacion = (
            f"El servicio promedio es {metrics['servicio']:.1f}/10: está en "
            "zona regular y todavía tiene margen antes de llegar a excelente."
        )
    else:
        decision = "Documentar y reconocer las prácticas de servicio actuales"
        justificacion = (
            f"El servicio promedio es {metrics['servicio']:.1f}/10. La "
            "prioridad es proteger lo que ya funciona y replicarlo."
        )
    filas.append([decision, justificacion])
    prioridades.append(_priority_quality(metrics["servicio"]))

    if metrics["producto"] < 5.0:
        decision = "Auditar espresso, molienda, leche e insumos"
        justificacion = (
            f"El producto promedio es {metrics['producto']:.1f}/10. Una "
            "revisión técnica puede explicar la pérdida de calidad percibida."
        )
    elif metrics["producto"] < 8.0:
        decision = "Estandarizar la receta y la calibración por turno"
        justificacion = (
            f"El producto promedio es {metrics['producto']:.1f}/10. La "
            "variación entre baristas es la oportunidad más clara."
        )
    else:
        decision = "Proteger proveedores y fichas técnicas del producto"
        justificacion = (
            f"El producto promedio es {metrics['producto']:.1f}/10. Es un "
            "diferenciador y no conviene arriesgarlo por reducir costos."
        )
    filas.append([decision, justificacion])
    prioridades.append(_priority_quality(metrics["producto"]))

    if metrics["baja"] >= 30.0:
        decision = "Rediseñar la experiencia para reducir la propina baja"
        justificacion = (
            f"El {metrics['baja']:.0f}% de los tickets queda en 10% o menos. "
            f"La propina promedio es {metrics['mamdani']:.1f}%."
        )
        prioridad_propina = "ALTA"
    elif metrics["alta"] < 25.0:
        decision = "Impulsar una meta de propina media-alta"
        justificacion = (
            f"Solo el {metrics['alta']:.0f}% de los tickets alcanza 15% o más. "
            f"El promedio actual es {metrics['mamdani']:.1f}%."
        )
        prioridad_propina = "MEDIA"
    else:
        decision = "Mantener el esquema actual y monitorear su estabilidad"
        justificacion = (
            f"El {metrics['alta']:.0f}% de los tickets ya alcanza propina alta; "
            "el reto es no deteriorar la experiencia."
        )
        prioridad_propina = "BAJA"
    filas.append([decision, justificacion])
    prioridades.append(prioridad_propina)

    if not resumen.empty:
        debil = resumen.loc[resumen["Promedio_Propina_Mamdani"].idxmin()]
        cluster_id = int(debil["Cluster_Asignado"])
        decision = f"Priorizar al clúster C{cluster_id} en la operación"
        justificacion = (
            f"Es el grupo con menor propina "
            f"({debil['Promedio_Propina_Mamdani']:.1f}%), producto "
            f"{debil['Promedio_Calidad_Producto']:.1f}/10 y servicio "
            f"{debil['Promedio_Calidad_Servicio']:.1f}/10."
        )
        prioridades.append(
            _priority_quality(
                min(
                    float(debil["Promedio_Calidad_Producto"]),
                    float(debil["Promedio_Calidad_Servicio"]),
                )
            )
        )
    else:
        decision = "Activar la segmentación FCM con más tickets"
        justificacion = (
            "No hay grupos estables todavía; se necesitan al menos tres tickets "
            "con calidades válidas y, idealmente, una muestra más amplia."
        )
        prioridades.append("ALTA")
    filas.append([decision, justificacion])

    if metrics["n"] < 100:
        decision = "Ampliar la muestra antes de fijar metas definitivas"
        justificacion = (
            f"El análisis usa {metrics['n']} tickets. Una muestra pequeña "
            "puede exagerar diferencias que no son estables."
        )
        prioridad_datos = "ALTA"
    elif fpc3 < 0.50:
        decision = "Revisar la calidad de los datos y repetir la segmentación"
        justificacion = (
            f"El FPC con tres grupos es {fpc3:.3f}; los perfiles se mezclan y "
            "las decisiones por segmento serían frágiles."
        )
        prioridad_datos = "ALTA"
    else:
        decision = "Monitorear propina, servicio y FPC cada mes"
        justificacion = (
            f"El FPC con tres grupos es {fpc3:.3f} y la muestra tiene "
            f"{metrics['n']:,} tickets. Hay base suficiente para comparar."
        )
        prioridad_datos = "BAJA"
    filas.append([decision, justificacion])
    prioridades.append(prioridad_datos)

    datos_tabla = [
        ["Decisión", "Justificación basada en datos", "Prioridad"],
        *[
            [decision, justificacion, prioridad]
            for (decision, justificacion), prioridad in zip(
                filas, prioridades
            )
        ],
    ]
    tabla = _styled_table(
        datos_tabla,
        [5.0 * cm, CONTENT_WIDTH - 7.4 * cm, 2.4 * cm],
        center_columns=(2,),
    )
    colores_prioridad = {
        "ALTA": colors.HexColor("#FFCDD2"),
        "MEDIA": colors.HexColor("#FFE0B2"),
        "BAJA": colors.HexColor("#C8E6C9"),
    }
    for index, prioridad in enumerate(prioridades, start=1):
        tabla.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (2, index),
                        (2, index),
                        colores_prioridad[prioridad],
                    ),
                    (
                        "FONTNAME",
                        (2, index),
                        (2, index),
                        FONT_BOLD,
                    ),
                ]
            )
        )

    objetivo = max(metrics["mamdani"] + 1.5, 12.0)
    seguimiento = _styled_table(
        [
            ["Indicador de avance", "Hoy", "Meta de referencia"],
            [
                "Propina promedio Mamdani",
                f"{metrics['mamdani']:.1f}%",
                f"{objetivo:.1f}% o más",
            ],
            [
                "Tickets con propina alta (≥15%)",
                f"{metrics['alta']:.0f}%",
                "Aumentar 5 puntos",
            ],
            [
                "Claridad de los grupos (FPC)",
                f"{fpc3:.3f}",
                "Mantener o superar 0.60",
            ],
        ],
        [7.5 * cm, 3.4 * cm, CONTENT_WIDTH - 10.9 * cm],
        center_columns=(1, 2),
    )

    return [
        _h1("Plan de acción"),
        _body(
            "Estas son las cinco decisiones que se desprenden del análisis. "
            "Cada una tiene una justificación con los datos actuales y una "
            "prioridad para ordenar el trabajo de las próximas semanas."
        ),
        tabla,
        Spacer(1, 0.35 * cm),
        _h2("Cómo medir el avance"),
        seguimiento,
        Spacer(1, 0.35 * cm),
        _callout(
            "Una meta razonable",
            "No se trata de perseguir el porcentaje más alto de propina, sino "
            "de mejorar la experiencia que la produce. Si la propina sube pero "
            "la satisfacción baja, la estrategia no es sostenible.",
        ),
        PageBreak(),
    ]

def _cierre(metrics: dict, fpc3: float) -> list:
    """Nota metodológica, límites del análisis y checklist de 30 días."""
    checklist = _styled_table(
        [
            ["Momento", "Acción concreta", "Evidencia que deja"],
            [
                "Días 1 a 7",
                "Medir producto y servicio en al menos 20 tickets nuevos.",
                "Tabla con promedios y casos atípicos.",
            ],
            [
                "Días 8 a 14",
                "Aplicar la acción prioritaria del plan en un turno piloto.",
                "Registro de lo probado y respuesta del equipo.",
            ],
            [
                "Días 15 a 21",
                "Comparar la propina del turno piloto contra el resto.",
                "Diferencia en puntos porcentuales.",
            ],
            [
                "Días 22 a 30",
                "Repetir este reporte con los datos acumulados.",
                "Nuevo FPC, nuevos clústeres y plan actualizado.",
            ],
        ],
        [3.3 * cm, 7.2 * cm, CONTENT_WIDTH - 10.5 * cm],
    )

    return [
        _h1("Nota metodológica y siguientes pasos"),
        _h2("Qué se analizó"),
        *_bullets(
            [
                f"{metrics['n']:,} tickets con calidad de producto, calidad de "
                "servicio y propina registrada.",
                "Un sistema Mamdani con reglas producto × servicio y "
                "defuzzificación por centroide.",
                "Una comparación con un sistema Sugeno de consecuencias "
                "lineales para validar el orden de magnitud.",
                "Una segmentación Fuzzy C-Means con tres grupos y su "
                "coeficiente de partición difusa (FPC).",
            ]
        ),
        _h2("Cómo se calculó"),
        *_bullets(
            [
                "Producto y servicio se normalizaron a una escala de 0 a 10 y "
                "se describieron con etiquetas difusas como malo, regular, "
                "bueno y excelente.",
                "Cada regla combina las etiquetas de producto y servicio y "
                "produce una consecuencia de propina; el centroide resume "
                "todas las reglas activadas en un solo porcentaje.",
                "Sugeno evalúa las mismas entradas con consecuencias lineales; "
                "sirve como control de coherencia, no como verdad absoluta.",
                "FCM asigna cada ticket parcialmente a varios grupos; el FPC "
                f"resume su nitidez. En este análisis, con c = 3, el FPC es "
                f"{fpc3:.3f}.",
            ]
        ),
        _h2("Límites que debes conocer"),
        _callout(
            "Este reporte orienta decisiones, no las automatiza",
            "La propina analizada es una estimación construida a partir de la "
            "calidad percibida; no es un monto cobrado ni una predicción "
            "individual. Con muestras pequeñas, las diferencias deben leerse "
            "como señales para observar, no como certezas.",
        ),
        *_bullets(
            [
                "La calidad la reporta quien atiende o quien captura el ticket: "
                "puede tener sesgos de percepción.",
                "Las etiquetas difusas son una simplificación acordada del "
                "negocio; otra cafetería podría definirlas distinto.",
                "El análisis muestra asociaciones, no relaciones causales "
                "demostradas.",
            ]
        ),
        _h2("Checklist de 30 días"),
        checklist,
        Spacer(1, 0.35 * cm),
        Paragraph(
            "Siguiente paso sugerido: elige una sola acción de prioridad ALTA, "
            "aplícala durante una semana y vuelve a generar este reporte. "
            "Comparar dos periodos vale más que acumular recomendaciones.",
            STYLES["body"],
        ),
        Spacer(1, 0.3 * cm),
        Paragraph(
            f"Reporte didáctico generado el {metrics['generado']} por "
            f"{AUTHOR}. {INSTITUTION}. Documento informativo para uso interno "
            "de la cafetería.",
            STYLES["small"],
        ),
    ]


# --------------------------------------------------------------------------- #
# Ensamblado del documento
# --------------------------------------------------------------------------- #
def _build_story(df: pd.DataFrame, metrics: dict) -> list:
    """Ensambla todas las secciones del reporte en orden de lectura."""
    story = []
    story.extend(_cover(metrics))
    story.extend(_resumen_ejecutivo(metrics))
    story.extend(_glosario())
    story.extend(_como_leer())
    story.extend(_ficha_membresias(df, metrics))
    story.extend(_ficha_relacion(df, metrics))
    story.extend(_ficha_comparacion(df, metrics))

    figura_fcm, resumen_fcm, fpc3 = _run_fcm(df)
    story.extend(_ficha_clusters(figura_fcm, resumen_fcm, fpc3, metrics))

    figura_fpc, valores_fpc = _fpc_analysis(df)
    story.extend(_ficha_fpc(figura_fpc, valores_fpc, fpc3, metrics))

    story.extend(_plan_accion(metrics, resumen_fcm, fpc3))
    story.extend(_cierre(metrics, fpc3))
    return story


def generate_didactic_pdf(df) -> bytes:
    """Genera el reporte didáctico en PDF y devuelve sus bytes.

    Args:
        df: DataFrame con los tickets. Se aceptan los alias de columnas
            definidos en :data:`_ALIASES`.

    Returns:
        bytes: Contenido del PDF listo para descargar.

    Raises:
        ValueError: Si no hay datos válidos para construir el reporte.
    """
    preparado = _prepare_dataframe(df)
    if preparado.empty:
        raise ValueError(
            "No hay tickets válidos para generar el reporte didáctico."
        )

    metricas = _metrics(preparado)
    historia = _build_story(preparado, metricas)

    buffer = io.BytesIO()
    documento = _DidacticDocTemplate(
        buffer,
        pagesize=A4,
        title=TITLE,
        author=AUTHOR,
        subject=SUBJECT,
        creator="SisDifusos",
        keywords=(
            "propinas, lógica difusa, Mamdani, Sugeno, FCM, cafetería, "
            "reporte didáctico"
        ),
    )
    documento.build(historia)
    return buffer.getvalue()




















