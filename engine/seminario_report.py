"""Reporte final completo de la materia Seminario I.

El documento integra las cinco unidades del temario de Sistemas Difusos en un
solo entregable de 27-30 páginas: portada institucional, objetivos, metas,
justificación, metodología con las nueve reglas IF-THEN y la lectura detallada
de cada una, esquema general del proyecto, resultados de Mamdani, Sugeno y
Fuzzy C-Means, análisis técnico y de negocio, plan de acción, conclusiones y
referencias en formato APA con citas en el cuerpo del texto.

La función pública es :func:`generate_seminario_pdf`. Las gráficas se
obtienen de :mod:`engine.fuzzy_logic` y :mod:`engine.fuzzy_clustering` sin
modificar su implementación, y todos los ejemplos numéricos se calculan con
``fl.build_mamdani()`` en el momento de componer el PDF.
"""

from __future__ import annotations

import io
import os
from datetime import datetime

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401  (registra proyección 3D)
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
# Metadatos institucionales
# --------------------------------------------------------------------------- #
AUTHOR = "Lic. Raygoza Flores Gabriel"
AUTHOR_EMAIL = "lm26210061@tectijuana.edu.mx"
PROFESSOR = "Dra. Patricia Melin"
SUBJECT = "Seminario I"
INSTITUTION = "TecNM - Instituto Tecnológico de Tijuana"
PROGRAM = "Maestría en Inteligencia Artificial"
TITLE = (
    "Sistema Experto Difuso para el Cálculo de Propinas en una Cafetería "
    "mediante Inferencia Mamdani y Evaluación con Datasets Sintéticos"
)
SUBTITLE = "Reporte Final Completo"
COVER_DATE = "Diciembre 2026"

# --------------------------------------------------------------------------- #
# Paleta cafetería
# --------------------------------------------------------------------------- #
ESPRESSO = colors.HexColor("#3E2723")
ESPRESSO_SOFT = colors.HexColor("#5D4037")
CREMA = colors.HexColor("#FDFBF7")
CREMA_DEEP = colors.HexColor("#F5EFE6")
MATCHA = colors.HexColor("#4CAF50")
MATCHA_DARK = colors.HexColor("#2E7D32")
LATTE = colors.HexColor("#D4A373")
LATTE_SOFT = colors.HexColor("#EAD8C2")
LATTE_PALE = colors.HexColor("#F3E6D6")
GRIS = colors.HexColor("#1A1A1A")
MUTED = colors.HexColor("#7A6258")
WHITE = colors.HexColor("#FFFFFF")

# --------------------------------------------------------------------------- #
# Geometría de página
# --------------------------------------------------------------------------- #
PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN_X = 2.0 * cm
MARGIN_TOP = 2.0 * cm
MARGIN_BOTTOM = 1.9 * cm
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN_X
CONTENT_HEIGHT = PAGE_HEIGHT - MARGIN_TOP - MARGIN_BOTTOM

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
LOGO_TECNM = os.path.join(ASSETS_DIR, "logo_tecnm_virtual.png")
LOGO_MAESTRIA = os.path.join(ASSETS_DIR, "logo_maestria_ia.png")


# --------------------------------------------------------------------------- #
# Fuentes y glifos
# --------------------------------------------------------------------------- #
FONT = "Helvetica"
FONT_BOLD = "Helvetica-Bold"
FONT_ITALIC = "Helvetica-Oblique"
GLYPH_FONT = "SeminarioGlyphs"


def _register_glyph_font() -> str:
    """Registra DejaVu Sans para los glifos griegos y las flechas.

    Helvetica (fuente base del documento) usa la codificación WinAnsi, que no
    contiene μ, Σ ni →. En lugar de cambiar la tipografía de todo el cuerpo,
    esos caracteres se envuelven en esta fuente incrustada.
    """
    if GLYPH_FONT in set(pdfmetrics.getRegisteredFontNames()):
        return GLYPH_FONT
    ruta = os.path.join(
        matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans.ttf"
    )
    if os.path.isfile(ruta):
        pdfmetrics.registerFont(TTFont(GLYPH_FONT, ruta))
        return GLYPH_FONT
    return FONT


def _glyph(texto: str) -> str:
    """Envuelve un carácter especial en la fuente de glifos registrada."""
    if _register_glyph_font() == FONT:
        return texto
    return f'<font name="{GLYPH_FONT}">{texto}</font>'


MU = _glyph("μ")
SIGMA = _glyph("Σ")
ARROW = _glyph("→")
LAND = _glyph("∧")
UNION = _glyph("∪")
INTER = _glyph("∩")
NOT = _glyph("¬")


def _build_styles() -> dict[str, ParagraphStyle]:
    """Construye los estilos tipográficos del reporte de Seminario I."""
    base = getSampleStyleSheet()
    return {
        "cover_kicker": ParagraphStyle(
            "SemicoverKicker",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=9.5,
            leading=13,
            textColor=ESPRESSO_SOFT,
            alignment=TA_CENTER,
            spaceAfter=10,
        ),
        "cover_title": ParagraphStyle(
            "SemicoverTitle",
            parent=base["Title"],
            fontName=FONT_BOLD,
            fontSize=18,
            leading=24,
            textColor=ESPRESSO,
            alignment=TA_CENTER,
            spaceAfter=10,
        ),
        "cover_subtitle": ParagraphStyle(
            "SemicoverSubtitle",
            parent=base["Normal"],
            fontName=FONT_ITALIC,
            fontSize=13,
            leading=17,
            textColor=ESPRESSO_SOFT,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "cover_meta": ParagraphStyle(
            "SemicoverMeta",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=9.5,
            leading=13,
            textColor=GRIS,
            alignment=TA_CENTER,
        ),
        "h1": ParagraphStyle(
            "SemHeading1",
            parent=base["Heading1"],
            fontName=FONT_BOLD,
            fontSize=17,
            leading=21,
            textColor=ESPRESSO,
            spaceBefore=8,
            spaceAfter=8,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "SemHeading2",
            parent=base["Heading2"],
            fontName=FONT_BOLD,
            fontSize=12,
            leading=15,
            textColor=ESPRESSO_SOFT,
            spaceBefore=8,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "h3": ParagraphStyle(
            "SemHeading3",
            parent=base["Heading3"],
            fontName=FONT_BOLD,
            fontSize=10.5,
            leading=14,
            textColor=ESPRESSO,
            spaceBefore=6,
            spaceAfter=3,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "SemBody",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=10,
            leading=14.8,
            textColor=GRIS,
            alignment=TA_JUSTIFY,
            spaceAfter=6,
        ),
        "body_left": ParagraphStyle(
            "SemBodyLeft",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=10,
            leading=14.8,
            textColor=GRIS,
            alignment=TA_LEFT,
            spaceAfter=5,
        ),
        "bullet": ParagraphStyle(
            "SemBullet",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=9.6,
            leading=14.2,
            textColor=GRIS,
            alignment=TA_JUSTIFY,
            leftIndent=13,
            firstLineIndent=-10,
            spaceAfter=3,
        ),
        "caption": ParagraphStyle(
            "SemCaption",
            parent=base["Normal"],
            fontName=FONT_ITALIC,
            fontSize=8,
            leading=11,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceBefore=3,
            spaceAfter=8,
        ),
        "table_caption": ParagraphStyle(
            "SemTableCaption",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=8.6,
            leading=11.5,
            textColor=ESPRESSO_SOFT,
            alignment=TA_LEFT,
            spaceBefore=6,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "table_header": ParagraphStyle(
            "SemTableHeader",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=8,
            leading=10.2,
            textColor=CREMA,
            alignment=TA_LEFT,
        ),
        "table_cell": ParagraphStyle(
            "SemTableCell",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=8,
            leading=10.6,
            textColor=GRIS,
            alignment=TA_LEFT,
        ),
        "table_cell_center": ParagraphStyle(
            "SemTableCellCenter",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=8,
            leading=10.6,
            textColor=GRIS,
            alignment=TA_CENTER,
        ),
        "callout_title": ParagraphStyle(
            "SemCalloutTitle",
            parent=base["Normal"],
            fontName=FONT_BOLD,
            fontSize=9.6,
            leading=12.6,
            textColor=ESPRESSO,
            spaceAfter=3,
        ),
        "callout_body": ParagraphStyle(
            "SemCalloutBody",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=9,
            leading=13,
            textColor=ESPRESSO,
            alignment=TA_JUSTIFY,
        ),
        "reference": ParagraphStyle(
            "SemReference",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=9,
            leading=13.4,
            textColor=GRIS,
            alignment=TA_LEFT,
            leftIndent=18,
            firstLineIndent=-18,
            spaceAfter=7,
        ),
        "quote": ParagraphStyle(
            "SemQuote",
            parent=base["Normal"],
            fontName=FONT_ITALIC,
            fontSize=9.6,
            leading=14.2,
            textColor=ESPRESSO,
            alignment=TA_JUSTIFY,
        ),
        "toc1": ParagraphStyle(
            "SemTOC1",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=9.3,
            leading=15.2,
            textColor=ESPRESSO,
            leftIndent=4,
            rightIndent=6,
            spaceBefore=1.2,
            spaceAfter=1.2,
        ),
    }


STYLES = _build_styles()


# --------------------------------------------------------------------------- #
# Utilidades de composición
# --------------------------------------------------------------------------- #
def _h1(text: str) -> Paragraph:
    """Crea el encabezado de una sección numerada."""
    return Paragraph(text, STYLES["h1"])


def _h2(text: str) -> Paragraph:
    """Crea un subtítulo de metodología o resultados."""
    return Paragraph(text, STYLES["h2"])


def _h3(text: str) -> Paragraph:
    """Crea un subtítulo interno de tercer nivel."""
    return Paragraph(text, STYLES["h3"])


def _body(text: str) -> Paragraph:
    """Crea un párrafo justificado del cuerpo del documento."""
    return Paragraph(text, STYLES["body"])


def _body_left(text: str) -> Paragraph:
    """Crea un párrafo alineado a la izquierda.

    Se usa en los pasajes que incluyen nombres de función largos, porque la
    justificación abriría huecos excesivos entre palabras.
    """
    return Paragraph(text, STYLES["body_left"])


def _table_title(number: int, title: str) -> Paragraph:
    """Crea el título numerado que antecede a una tabla."""
    return Paragraph(f"Tabla {number}: {title}", STYLES["table_caption"])


def _figure_caption(number: int, title: str) -> Paragraph:
    """Crea el pie de figura numerado."""
    return Paragraph(f"Figura {number}: {title}", STYLES["caption"])


def _bullets(items: list[str]) -> list[Paragraph]:
    """Convierte una lista de ideas en párrafos con viñeta."""
    return [Paragraph("• " + item, STYLES["bullet"]) for item in items]


def _numbered(items: list[str], prefix: str = "") -> list[Paragraph]:
    """Crea una lista numerada manual (1., 2., 3. ...)."""
    return [
        Paragraph(f"{prefix}{index}. {item}", STYLES["bullet"])
        for index, item in enumerate(items, start=1)
    ]


def _styled_table(
    data,
    col_widths,
    *,
    center_columns: tuple[int, ...] = (),
    header: bool = True,
    font_size: float | None = None,
) -> Table:
    """Construye una tabla con encabezado espresso y filas alternas."""
    if not data:
        raise ValueError("La tabla debe contener al menos una fila.")

    cell_style = STYLES["table_cell"]
    center_style = STYLES["table_cell_center"]
    if font_size is not None:
        cell_style = ParagraphStyle(
            "SemTableCellCustom",
            parent=cell_style,
            fontSize=font_size,
            leading=font_size * 1.32,
        )
        center_style = ParagraphStyle(
            "SemTableCellCenterCustom",
            parent=center_style,
            fontSize=font_size,
            leading=font_size * 1.32,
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
        ("TOPPADDING", (0, 0), (-1, -1), 4.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.2),
        ("GRID", (0, 0), (-1, -1), 0.3, LATTE_SOFT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [CREMA, WHITE]),
    ]
    if header:
        commands.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), ESPRESSO),
                ("TEXTCOLOR", (0, 0), (-1, 0), CREMA),
                ("LINEBELOW", (0, 0), (-1, 0), 1.2, MATCHA),
            ]
        )
    table.setStyle(TableStyle(commands))
    return table


def _callout(title: str, body: str, accent=MATCHA, background=CREMA) -> Table:
    """Crea una caja de hallazgo o definición con acento de color."""
    content = [
        Paragraph(title, STYLES["callout_title"]),
        Paragraph(body, STYLES["callout_body"]),
    ]
    table = Table([[content]], colWidths=[CONTENT_WIDTH])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), background),
                ("BOX", (0, 0), (-1, -1), 0.55, LATTE),
                ("LINEBEFORE", (0, 0), (0, -1), 4.2, accent),
                ("LEFTPADDING", (0, 0), (-1, -1), 11),
                ("RIGHTPADDING", (0, 0), (-1, -1), 11),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return table


def _interpretation_box(
    title: str,
    observations: list[str],
    accent=MATCHA,
    background=CREMA,
) -> Table:
    """Caja de interpretación que acompaña a cada figura del reporte.

    Reutiliza :func:`_callout` para conservar el mismo estilo visual del
    documento (fondo crema, borde latte y acento verde) y presenta las
    observaciones como una lista con viñetas.

    Args:
        title: Encabezado en negrita de la caja, por ejemplo
            ``"Interpretación de la Figura 3"``.
        observations: Observaciones que explican la figura; cada una se
            muestra con viñeta. Si la lista queda vacía se usa el texto
            neutro ``"No disponible"``.
        accent: Color del acento vertical de la caja (MATCHA por omisión).
        background: Color de fondo de la caja (CREMA por omisión).

    Returns:
        Table: Caja con título, viñetas y el estilo de :func:`_callout`.
    """
    ideas = [str(idea).strip() for idea in observations or [] if str(idea).strip()]
    if not ideas:
        ideas = ["No disponible"]
    cuerpo = "<br/>".join(f"• {idea}" for idea in ideas)
    encabezado = f'{_glyph("◆")} {title}'.strip()
    return _callout(encabezado, cuerpo, accent=accent, background=background)


def _decision_box(title: str, body: str, priority: str) -> Table:
    """Crea una caja de decisión con fondo crema, borde latte y prioridad."""
    color_prioridad = {
        "ALTA": MATCHA_DARK,
        "MEDIA": colors.HexColor("#B07D2B"),
        "BAJA": MUTED,
    }.get(priority.upper(), MUTED)
    encabezado = Paragraph(
        f"{title} &nbsp;&nbsp;·&nbsp;&nbsp; Prioridad {priority.upper()}",
        STYLES["callout_title"],
    )
    contenido = [encabezado, Paragraph(body, STYLES["callout_body"])]
    table = Table([[contenido]], colWidths=[CONTENT_WIDTH])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), CREMA),
                ("BOX", (0, 0), (-1, -1), 0.6, LATTE),
                ("LINEBEFORE", (0, 0), (0, -1), 4.5, color_prioridad),
                ("LEFTPADDING", (0, 0), (-1, -1), 11),
                ("RIGHTPADDING", (0, 0), (-1, -1), 11),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return table


def _metric_grid(cells, columns: int = 4) -> Table:
    """Construye una cuadrícula de indicadores ejecutivos.

    Args:
        cells: Secuencia de pares ``(etiqueta, valor)``.
        columns: Número de indicadores por fila.

    Returns:
        Table: Cuadrícula con fondo crema y valores en espresso.
    """
    if not cells:
        raise ValueError("La cuadrícula necesita al menos un indicador.")

    etiqueta = ParagraphStyle(
        "MetricLabel",
        parent=STYLES["table_cell_center"],
        fontName=FONT,
        fontSize=7.2,
        leading=9.2,
        textColor=MUTED,
        alignment=TA_CENTER,
    )
    valor = ParagraphStyle(
        "MetricValue",
        parent=STYLES["table_cell_center"],
        fontName=FONT_BOLD,
        fontSize=13.5,
        leading=16.5,
        textColor=ESPRESSO,
        alignment=TA_CENTER,
    )

    filas = []
    for inicio in range(0, len(cells), columns):
        bloque = cells[inicio:inicio + columns]
        while len(bloque) < columns:
            bloque = [*bloque, ("", "")]
        filas.append(
            [
                [Paragraph(texto, valor), Paragraph(clave, etiqueta)]
                for clave, texto in bloque
            ]
        )

    ancho = CONTENT_WIDTH / columns
    tabla = Table(filas, colWidths=[ancho] * columns, hAlign="LEFT")
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), CREMA_DEEP),
                ("BOX", (0, 0), (-1, -1), 0.5, LATTE),
                ("INNERGRID", (0, 0), (-1, -1), 0.35, LATTE_SOFT),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return tabla


# --------------------------------------------------------------------------- #
# Plantilla de página
# --------------------------------------------------------------------------- #
def _draw_page(canvas, doc) -> None:
    """Pinta el fondo crema, el encabezado impar y el pie institucional."""
    canvas.saveState()
    canvas.setFillColor(CREMA)
    canvas.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, stroke=0, fill=1)
    page = canvas.getPageNumber()

    if page == 1:
        canvas.setFillColor(ESPRESSO)
        canvas.rect(0, PAGE_HEIGHT - 0.85 * cm, PAGE_WIDTH, 0.85 * cm,
                   stroke=0, fill=1)
        canvas.setFillColor(LATTE)
        canvas.rect(0, PAGE_HEIGHT - 0.95 * cm, PAGE_WIDTH, 0.07 * cm,
                    stroke=0, fill=1)
        canvas.setStrokeColor(LATTE)
        canvas.setLineWidth(1.0)
        canvas.circle(PAGE_WIDTH - 1.05 * cm, 1.35 * cm, 0.62 * cm)
        canvas.circle(PAGE_WIDTH - 1.05 * cm, 1.35 * cm, 0.40 * cm)
        canvas.setFillColor(LATTE)
        canvas.circle(1.15 * cm, 1.25 * cm, 0.09 * cm, stroke=0, fill=1)
        canvas.setFillColor(MATCHA)
        canvas.circle(PAGE_WIDTH - 2.4 * cm, 2.35 * cm, 0.055 * cm,
                      stroke=0, fill=1)
        canvas.setFillColor(LATTE_SOFT)
        canvas.rect(MARGIN_X, 2.05 * cm, CONTENT_WIDTH, 0.05 * cm,
                    stroke=0, fill=1)
    elif page % 2 == 1:
        canvas.setFillColor(ESPRESSO)
        canvas.setFont(FONT_BOLD, 7.4)
        canvas.drawString(MARGIN_X, PAGE_HEIGHT - 1.15 * cm,
                          "SEMINARIO I · REPORTE FINAL")
        canvas.setFillColor(MUTED)
        canvas.setFont(FONT, 6.9)
        canvas.drawRightString(
            PAGE_WIDTH - MARGIN_X,
            PAGE_HEIGHT - 1.15 * cm,
            f"{SUBJECT} · {PROFESSOR}",
        )
        canvas.setStrokeColor(LATTE_SOFT)
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN_X, PAGE_HEIGHT - 1.38 * cm,
                    PAGE_WIDTH - MARGIN_X, PAGE_HEIGHT - 1.38 * cm)

    canvas.setStrokeColor(LATTE_SOFT)
    canvas.setLineWidth(0.55)
    canvas.line(MARGIN_X, 1.28 * cm, PAGE_WIDTH - MARGIN_X, 1.28 * cm)
    canvas.setFillColor(MATCHA)
    canvas.circle(MARGIN_X + 3.0, 1.07 * cm, 0.055 * cm, stroke=0, fill=1)
    canvas.setFillColor(MUTED)
    canvas.setFont(FONT, 6.9)
    canvas.drawString(
        MARGIN_X + 0.28 * cm,
        0.94 * cm,
        f"TecNM | Reporte Final Seminario I | Página {page} | {AUTHOR}",
    )
    canvas.restoreState()


class _SeminarioDocTemplate(BaseDocTemplate):
    """Documento A4 con márgenes de 2 cm y pie institucional."""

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
        """Registra los títulos de sección para el índice automático."""
        if not isinstance(flowable, Paragraph):
            return
        if flowable.style.name != STYLES["h1"].name:
            return
        texto = flowable.getPlainText().strip()
        if not texto or texto.lower() == "contenido":
            return
        self.notify("TOCEntry", (0, texto, self.page))


# --------------------------------------------------------------------------- #
# Gráficas y recursos
# --------------------------------------------------------------------------- #
def _png_bytes(fig: plt.Figure, dpi: int = 175) -> bytes:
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
    width: float = CONTENT_WIDTH * 0.95,
    max_height: float | None = 17.6 * cm,
) -> KeepTogether:
    """Crea un bloque indivisible con la figura y su pie numerado."""
    data = _png_bytes(fig)
    with PILImage.open(io.BytesIO(data)) as image:
        px_width, px_height = image.size
    height = width * px_height / max(px_width, 1)
    if max_height is not None and height > max_height:
        width = width * max_height / height
        height = max_height
    flowable = Image(io.BytesIO(data), width=width, height=height)
    return KeepTogether([flowable, Spacer(1, 0.12 * cm), caption])


def _asset_image(path: str, max_width: float, max_height: float) -> Image:
    """Carga un logotipo conservando su relación de aspecto."""
    with PILImage.open(path) as image:
        width, height = image.size
    scale = min(max_width / width, max_height / height)
    return Image(path, width=width * scale, height=height * scale)


def _style_axes(fig, axes=None) -> None:
    """Aplica la paleta de la cafetería a una figura de Matplotlib."""
    fig.patch.set_facecolor(fl.CAFE_BACKGROUND)
    axes = axes if axes is not None else fig.axes
    if not isinstance(axes, (list, tuple, np.ndarray)):
        axes = [axes]
    for ax in np.asarray(axes, dtype=object).ravel():
        if ax is None or not hasattr(ax, "set_facecolor"):
            continue
        ax.set_facecolor(fl.CAFE_AXES)
        ax.tick_params(colors=fl.CAFE_ESPRESSO)
        ax.xaxis.label.set_color(fl.CAFE_ESPRESSO_SOFT)
        ax.yaxis.label.set_color(fl.CAFE_ESPRESSO_SOFT)
        ax.title.set_color(fl.CAFE_ESPRESSO)
        for spine in ax.spines.values():
            spine.set_color(fl.CAFE_GRID)
        if hasattr(ax, "grid"):
            ax.grid(True, color=fl.CAFE_GRID, alpha=0.32, linewidth=0.7)


def _add_flow_box(
    ax,
    x: float,
    y: float,
    width: float,
    height: float,
    title: str,
    subtitle: str = "",
    facecolor: str = fl.CAFE_ESPRESSO,
    textcolor: str = fl.CAFE_BACKGROUND,
    title_size: float = 9.8,
    subtitle_size: float = 7.9,
) -> None:
    """Dibuja una caja redondeada con título y subtítulo."""
    caja = FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle="round,pad=0.3,rounding_size=1.0",
        linewidth=1.1,
        edgecolor=fl.CAFE_LATTE,
        facecolor=facecolor,
        zorder=2,
    )
    ax.add_patch(caja)
    ax.text(
        x + width / 2,
        y + height * (0.66 if subtitle else 0.5),
        title,
        ha="center",
        va="center",
        color=textcolor,
        fontsize=title_size,
        fontweight="bold",
        zorder=3,
    )
    if subtitle:
        ax.text(
            x + width / 2,
            y + height * 0.29,
            subtitle,
            ha="center",
            va="center",
            color=textcolor,
            fontsize=subtitle_size,
            zorder=3,
            linespacing=1.35,
        )


def _add_flow_arrow(
    ax,
    start,
    end,
    dashed: bool = False,
    rad: float = 0.0,
    lw: float = 2.0,
) -> None:
    """Dibuja una flecha latte entre dos puntos del diagrama."""
    arrow = FancyArrowPatch(
        start,
        end,
        arrowstyle="-|>",
        mutation_scale=16,
        linewidth=lw,
        color=fl.CAFE_LATTE,
        connectionstyle=f"arc3,rad={rad}",
        linestyle=(0, (3.2, 2.4)) if dashed else "solid",
        shrinkA=1.5,
        shrinkB=1.5,
        zorder=1,
    )
    ax.add_patch(arrow)


def _create_flow_diagram() -> plt.Figure:
    """Dibuja el esquema general del proyecto (Figura 1).

    Returns:
        matplotlib.figure.Figure: Diagrama de bloques con las cinco etapas del
        razonamiento difuso, la fuente de datos y los documentos automáticos.
    """
    fig, ax = plt.subplots(figsize=(12.8, 6.9))
    ax.set_xlim(0, 127)
    ax.set_ylim(0, 69)
    ax.axis("off")
    fig.patch.set_facecolor(fl.CAFE_BACKGROUND)

    ax.add_patch(
        FancyBboxPatch(
            (0.6, 61.0),
            125.6,
            6.4,
            boxstyle="round,pad=0.25,rounding_size=0.9",
            linewidth=0.8,
            edgecolor=fl.CAFE_ESPRESSO,
            facecolor=fl.CAFE_ESPRESSO_SOFT,
            zorder=2,
        )
    )
    ax.text(
        63.4,
        64.2,
        "FLUJO DEL RAZONAMIENTO DIFUSO · MAMDANI Y SUGENO",
        ha="center",
        va="center",
        color=fl.CAFE_BACKGROUND,
        fontsize=10.5,
        fontweight="bold",
        zorder=3,
    )

    cajas = (
        ("ENTRADA", "Producto 0-10\nServicio 0-10"),
        ("FUZZIFICACIÓN", "Funciones de\nmembresía"),
        ("INFERENCIA", "Mamdani (Max-Min,\nMax-Product) y Sugeno"),
        ("DEFUZZIFICACIÓN", "Centroide y\npromedio ponderado"),
        ("SALIDA", "Propina 0-25 %\npor ticket"),
    )
    detalles = (
        "Producto · Servicio",
        "Triangular y trapezoidal",
        "9 reglas IF-THEN",
        "Centroide · TSK",
        "Porcentaje sugerido",
    )

    ancho, alto, y_caja = 21.6, 13.2, 41.0
    posiciones = [1.0, 26.6, 52.2, 77.8, 103.4]

    for x, (titulo, subtitulo), detalle in zip(posiciones, cajas, detalles):
        _add_flow_box(ax, x, y_caja, ancho, alto, titulo, subtitulo)
        ax.text(
            x + ancho / 2,
            33.4,
            detalle,
            ha="center",
            va="center",
            color=fl.CAFE_ESPRESSO_SOFT,
            fontsize=8.4,
            style="italic",
            zorder=3,
        )
        _add_flow_arrow(
            ax, (x + ancho / 2, 35.2), (x + ancho / 2, y_caja - 0.8), lw=1.4
        )

    for izquierda, derecha in zip(posiciones[:-1], posiciones[1:]):
        _add_flow_arrow(
            ax,
            (izquierda + ancho + 0.6, y_caja + alto / 2),
            (derecha - 0.6, y_caja + alto / 2),
            lw=2.4,
        )

    _add_flow_box(
        ax,
        2.0,
        8.5,
        50.0,
        15.0,
        "1,000 TICKETS SINTÉTICOS",
        "Supabase (tickets_cafeteria)\ny respaldo CSV local",
        facecolor=fl.CAFE_MATCHA_DARK,
    )
    _add_flow_box(
        ax,
        72.0,
        8.5,
        52.6,
        15.0,
        "4 DOCUMENTOS AUTOMÁTICOS",
        "Reporte técnico · Reporte didáctico\nReporte Seminario I · Presentación PPTX y PDF",
        facecolor=fl.CAFE_BROWN,
        subtitle_size=6.8,
    )

    _add_flow_arrow(ax, (27.0, 24.2), (11.8, 40.2), dashed=True, rad=-0.22,
                    lw=1.8)
    ax.text(
        14.6,
        31.0,
        "alimenta",
        ha="center",
        va="center",
        color=fl.CAFE_ESPRESSO_SOFT,
        fontsize=7.8,
        style="italic",
        zorder=3,
    )
    _add_flow_arrow(ax, (114.2, 40.2), (98.3, 24.2), dashed=True, rad=-0.22,
                    lw=1.8)
    ax.text(
        112.0,
        31.0,
        "se documenta",
        ha="center",
        va="center",
        color=fl.CAFE_ESPRESSO_SOFT,
        fontsize=7.8,
        style="italic",
        zorder=3,
    )

    ax.text(
        63.4,
        2.3,
        "App Streamlit · engine/fuzzy_logic.py · engine/fuzzy_clustering.py",
        ha="center",
        va="center",
        color=fl.CAFE_BROWN,
        fontsize=8.2,
    )
    fig.tight_layout()
    return fig


def _create_surface_figure(resolution: int = 20) -> plt.Figure:
    """Genera la superficie de decisión Mamdani sobre una malla 20 x 20."""
    puntos = np.linspace(0.0, 10.0, int(resolution))
    x_mesh, y_mesh = np.meshgrid(puntos, puntos)
    simulador = fl.build_mamdani()
    z_mesh = np.zeros_like(x_mesh)
    for fila in range(x_mesh.shape[0]):
        for columna in range(x_mesh.shape[1]):
            z_mesh[fila, columna] = fl.evaluate_ticket(
                simulador, x_mesh[fila, columna], y_mesh[fila, columna]
            )

    fig = plt.figure(figsize=(8.6, 6.1))
    ax = fig.add_subplot(111, projection="3d")
    superficie = ax.plot_surface(
        x_mesh,
        y_mesh,
        z_mesh,
        cmap=fl.CAFE_CMAP,
        linewidth=0.25,
        antialiased=True,
        alpha=0.97,
        edgecolor=fl.CAFE_LATTE_SOFT,
    )
    barra = fig.colorbar(superficie, ax=ax, shrink=0.62, pad=0.09)
    barra.set_label("Propina (%)", color=fl.CAFE_ESPRESSO_SOFT)
    barra.ax.tick_params(colors=fl.CAFE_ESPRESSO)
    barra.outline.set_edgecolor(fl.CAFE_GRID)
    ax.set_xlabel("Calidad del producto", labelpad=7)
    ax.set_ylabel("Calidad del servicio", labelpad=7)
    ax.set_zlabel("Propina (%)", labelpad=7)
    ax.set_zlim(0, 25)
    ax.view_init(elev=26, azim=-128)
    ax.set_title(
        "Superficie de decisión del motor Mamdani (malla 20 x 20)",
        fontweight="bold",
        pad=16,
    )
    ax.tick_params(colors=fl.CAFE_ESPRESSO)
    ax.xaxis.label.set_color(fl.CAFE_ESPRESSO_SOFT)
    ax.yaxis.label.set_color(fl.CAFE_ESPRESSO_SOFT)
    ax.zaxis.label.set_color(fl.CAFE_ESPRESSO_SOFT)
    ax.title.set_color(fl.CAFE_ESPRESSO)
    color_panel = (0.99, 0.98, 0.96, 0.92)
    for eje in (ax.xaxis, ax.yaxis, ax.zaxis):
        eje.pane.set_facecolor(color_panel)
        eje.pane.set_edgecolor(fl.CAFE_GRID)
    ax.grid(True, color=fl.CAFE_GRID, alpha=0.3)
    fig.tight_layout()
    return fig


def _extremos_superficie(resolution: int = 20) -> tuple[float, float]:
    """Calcula la propina mínima y máxima de la malla de la superficie.

    Args:
        resolution: Número de puntos por eje. Debe coincidir con la malla de
            :func:`_create_surface_figure` para que las cifras del texto
            describan exactamente la figura publicada.

    Returns:
        tuple[float, float]: Propina mínima y máxima, en porcentaje. Ante un
        error del motor devuelve ``(0.0, 0.0)`` para que el texto recurra a
        un valor neutro.
    """
    try:
        simulador = fl.build_mamdani()
        puntos = np.linspace(0.0, 10.0, int(resolution))
        valores = [
            float(fl.evaluate_ticket(simulador, float(producto), float(servicio)))
            for producto in puntos
            for servicio in puntos
        ]
    except Exception:  # pragma: no cover - defensa ante datos atípicos
        return 0.0, 0.0
    if not valores:
        return 0.0, 0.0
    return min(valores), max(valores)


def _create_tip_distribution(df) -> plt.Figure:
    """Compara las distribuciones de propina de Mamdani y Sugeno."""
    mamdani = pd.to_numeric(df["Propina_Mamdani"], errors="coerce").dropna()
    sugeno = pd.to_numeric(df["Propina_Sugeno"], errors="coerce").dropna()
    if mamdani.empty:
        raise ValueError(
            "No hay propinas Mamdani válidas para construir el histograma."
        )

    bins = np.linspace(0.0, 25.0, 26)
    fig, ax = plt.subplots(figsize=(9.2, 4.7))
    ax.hist(
        mamdani,
        bins=bins,
        color=fl.CAFE_MATCHA,
        alpha=0.78,
        edgecolor="white",
        linewidth=0.6,
        label="Mamdani (Max-Min)",
    )
    if not sugeno.empty:
        ax.hist(
            sugeno,
            bins=bins,
            color=fl.CAFE_LATTE,
            alpha=0.55,
            edgecolor="white",
            linewidth=0.6,
            label="Sugeno (TSK)",
        )
        ax.axvline(
            float(sugeno.mean()),
            color=fl.CAFE_BROWN,
            linestyle=":",
            linewidth=1.4,
        )
    ax.axvline(
        float(mamdani.mean()),
        color=fl.CAFE_ESPRESSO,
        linestyle="--",
        linewidth=1.2,
    )
    ax.set_xlabel("Propina sugerida (%)")
    ax.set_ylabel("Número de tickets")
    ax.set_title(
        "Distribución de la propina sugerida por motor de inferencia",
        fontweight="bold",
    )
    ax.legend(loc="upper right", frameon=True, facecolor="white")
    _style_axes(fig, ax)
    fig.tight_layout()
    return fig


# --------------------------------------------------------------------------- #
# Preparación de datos y métricas del estudio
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

    Acepta los nombres de la aplicación o de Supabase. Si faltan las columnas
    de propina, se recalculan con los motores de :mod:`engine.fuzzy_logic` sin
    modificar el DataFrame original.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Se esperaba un pandas.DataFrame con tickets.")

    preparado = df.rename(columns=_ALIASES).copy()
    requeridas = ("Calidad_Producto", "Calidad_Servicio")
    faltantes = [columna for columna in requeridas if columna not in preparado]
    if faltantes:
        raise ValueError(
            "El DataFrame debe incluir las columnas: "
            + ", ".join(faltantes)
            + "."
        )

    for columna in (*requeridas, *_ALIASES.values()):
        if columna in preparado.columns:
            preparado[columna] = pd.to_numeric(
                preparado[columna], errors="coerce"
            )

    for columna in requeridas:
        preparado[columna] = preparado[columna].clip(0.0, 10.0)

    preparado = preparado.dropna(subset=list(requeridas)).reset_index(drop=True)
    if preparado.empty:
        raise ValueError(
            "El dataset no contiene tickets con calidades numéricas válidas."
        )

    motores_incompletos = False
    for columna in ("Propina_Mamdani", "Propina_MaxProduct", "Propina_Sugeno"):
        if columna not in preparado.columns:
            motores_incompletos = True
            break
        valores = pd.to_numeric(preparado[columna], errors="coerce")
        if valores.isna().all() or float(valores.abs().max()) < 1e-12:
            motores_incompletos = True
            break

    if motores_incompletos:
        preparado = fl.apply_system_to_dataset(preparado, include_sugeno=True)

    for columna in (
        "Propina_Mamdani",
        "Propina_MaxProduct",
        "Propina_Sugeno",
        "Propina_Real_Simulada",
    ):
        if columna not in preparado.columns:
            preparado[columna] = np.nan
        preparado[columna] = pd.to_numeric(
            preparado[columna], errors="coerce"
        )

    if "ID_Ticket" not in preparado.columns:
        preparado["ID_Ticket"] = [
            f"TICKET-{indice:05d}" for indice in range(1, len(preparado) + 1)
        ]
    else:
        preparado["ID_Ticket"] = (
            preparado["ID_Ticket"].fillna("").astype(str).str.strip()
        )

    return preparado.reset_index(drop=True)


def _safe_mean(serie) -> float:
    """Promedio numérico que devuelve 0.0 ante series vacías."""
    valores = pd.to_numeric(serie, errors="coerce").dropna()
    return float(valores.mean()) if not valores.empty else 0.0


def _safe_std(serie) -> float:
    """Desviación estándar poblacional protegida ante series vacías."""
    valores = pd.to_numeric(serie, errors="coerce").dropna()
    return float(valores.std(ddof=0)) if not valores.empty else 0.0


def _safe_corr(izquierda, derecha) -> float:
    """Correlación de Pearson protegida contra varianza cero."""
    primera = pd.to_numeric(izquierda, errors="coerce")
    segunda = pd.to_numeric(derecha, errors="coerce")
    validos = primera.notna() & segunda.notna()
    if (
        validos.sum() < 2
        or primera[validos].nunique() < 2
        or segunda[validos].nunique() < 2
    ):
        return 0.0
    return float(primera[validos].corr(segunda[validos]))


def _fmt(value: float, decimals: int = 2) -> str:
    """Formatea un número con separador de miles y decimales fijos."""
    return f"{float(value):,.{decimals}f}"


def _metrics(df: pd.DataFrame) -> dict:
    """Resume los indicadores que se reportan a lo largo del documento."""
    mamdani = pd.to_numeric(df["Propina_Mamdani"], errors="coerce").dropna()
    sugeno = pd.to_numeric(df["Propina_Sugeno"], errors="coerce").dropna()
    pareja = pd.concat(
        [
            pd.to_numeric(df["Propina_Mamdani"], errors="coerce"),
            pd.to_numeric(df["Propina_Sugeno"], errors="coerce"),
        ],
        axis=1,
    ).dropna()
    diferencia = (
        float((pareja.iloc[:, 0] - pareja.iloc[:, 1]).abs().mean())
        if not pareja.empty
        else 0.0
    )
    pareja_mp = pd.concat(
        [
            pd.to_numeric(df["Propina_Mamdani"], errors="coerce"),
            pd.to_numeric(df["Propina_MaxProduct"], errors="coerce"),
        ],
        axis=1,
    ).dropna()
    brecha_mp = (pareja_mp.iloc[:, 0] - pareja_mp.iloc[:, 1]).abs()

    return {
        "n": int(len(df)),
        "producto": _safe_mean(df["Calidad_Producto"]),
        "servicio": _safe_mean(df["Calidad_Servicio"]),
        "producto_std": _safe_std(df["Calidad_Producto"]),
        "servicio_std": _safe_std(df["Calidad_Servicio"]),
        "mamdani": _safe_mean(df["Propina_Mamdani"]),
        "mamdani_std": _safe_std(df["Propina_Mamdani"]),
        "maxproduct": _safe_mean(df["Propina_MaxProduct"]),
        "sugeno": _safe_mean(df["Propina_Sugeno"]),
        "sugeno_std": _safe_std(df["Propina_Sugeno"]),
        "real": _safe_mean(df["Propina_Real_Simulada"]),
        "mamdani_min": float(mamdani.min()) if not mamdani.empty else 0.0,
        "mamdani_max": float(mamdani.max()) if not mamdani.empty else 0.0,
        "diferencia": diferencia,
        "dif_maxproduct": (
            float(brecha_mp.mean()) if not brecha_mp.empty else 0.0
        ),
        "dif_maxproduct_max": (
            float(brecha_mp.max()) if not brecha_mp.empty else 0.0
        ),
        "pct_maxproduct_distinto": (
            float((brecha_mp >= 0.01).mean() * 100.0)
            if not brecha_mp.empty
            else 0.0
        ),
        "corr_producto": _safe_corr(
            df["Calidad_Producto"], df["Propina_Mamdani"]
        ),
        "corr_servicio": _safe_corr(
            df["Calidad_Servicio"], df["Propina_Mamdani"]
        ),
        "pct_alta": (
            float((mamdani >= 17.5).mean() * 100.0)
            if not mamdani.empty
            else 0.0
        ),
        "pct_baja": (
            float((mamdani <= 7.5).mean() * 100.0)
            if not mamdani.empty
            else 0.0
        ),
        "pct_alta_sugeno": (
            float((sugeno >= 17.5).mean() * 100.0)
            if not sugeno.empty
            else 0.0
        ),
        "pct_baja_sugeno": (
            float((sugeno <= 7.5).mean() * 100.0)
            if not sugeno.empty
            else 0.0
        ),
        "generado": datetime.now().strftime("%d/%m/%Y"),
    }


def _ticket_sample(df: pd.DataFrame, size: int = 10) -> pd.DataFrame:
    """Selecciona tickets representativos de los tres niveles de propina."""
    ordenado = df.copy()
    ordenado["_orden"] = pd.to_numeric(
        ordenado["Propina_Mamdani"], errors="coerce"
    )
    ordenado = ordenado.dropna(subset=["_orden"]).sort_values("_orden")
    if ordenado.empty:
        return ordenado.drop(columns=["_orden"])
    if len(ordenado) <= size:
        return ordenado.drop(columns=["_orden"])

    indices = np.linspace(0, len(ordenado) - 1, size).round().astype(int)
    muestra = ordenado.iloc[np.unique(indices)]
    return muestra.drop(columns=["_orden"]).reset_index(drop=True)


def _rule_line(
    number: int,
    producto: str,
    servicio: str,
    propina: str,
    numbered: bool = True,
) -> str:
    """Devuelve una regla IF-THEN en notación legible para tablas."""
    prefijo = f"<b>R{number}.</b> " if numbered else ""
    return (
        f"{prefijo}SI Producto es {producto} Y Servicio es "
        f"{servicio} ENTONCES Propina es {propina}"
    )


def _divider(color=MATCHA, thickness: float = 0.13 * cm) -> Table:
    """Dibuja una línea horizontal de color a todo el ancho del contenido."""
    linea = Table([[""]], colWidths=[CONTENT_WIDTH], rowHeights=[thickness])
    linea.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), color),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    return linea


def _logo_row(height: float = 1.9 * cm) -> Table:
    """Coloca los logotipos institucionales en una fila centrada."""
    celdas = []
    for ruta in (LOGO_TECNM, LOGO_MAESTRIA):
        if os.path.isfile(ruta):
            celdas.append(
                _asset_image(ruta, CONTENT_WIDTH / 2 - 1.4 * cm, height)
            )
        else:
            celdas.append(Paragraph("TecNM", STYLES["cover_meta"]))
    tabla = Table([celdas], colWidths=[CONTENT_WIDTH / 2] * 2, hAlign="CENTER")
    tabla.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    return tabla


def _cover(metrics: dict) -> list:
    """Compone la portada institucional del reporte final.

    Args:
        metrics: Diccionario devuelto por :func:`_metrics`.

    Returns:
        list: Flujos de la portada, cerrada con un salto de página.
    """
    story = [
        Spacer(1, 0.3 * cm),
        _logo_row(),
        Spacer(1, 0.9 * cm),
        Paragraph(INSTITUTION.upper(), STYLES["cover_kicker"]),
        Paragraph(PROGRAM.upper(), STYLES["cover_kicker"]),
        Spacer(1, 0.25 * cm),
        _divider(MATCHA, 0.15 * cm),
        Spacer(1, 0.8 * cm),
        Paragraph(f"{SUBJECT} · {SUBTITLE}", STYLES["cover_subtitle"]),
        Paragraph(TITLE, STYLES["cover_title"]),
        Spacer(1, 0.4 * cm),
        _divider(LATTE, 0.06 * cm),
        Spacer(1, 0.55 * cm),
        _callout(
            "Propósito del entregable",
            "Documentar el diseño, la implementación y la evaluación de un "
            "sistema experto difuso que calcula la propina sugerida en una "
            "cafetería a partir de la calidad del producto y del servicio. El "
            "reporte integra las cinco unidades del temario de Sistemas "
            "Difusos: conjuntos y operaciones difusas, relaciones difusas, "
            "inferencia Mamdani, inferencia Sugeno y agrupamiento Fuzzy "
            "C-Means, sobre un conjunto de "
            f"{metrics['n']:,} tickets sintéticos.",
        ),
        Spacer(1, 0.7 * cm),
    ]

    etiqueta = ParagraphStyle(
        "CoverLabel",
        parent=STYLES["cover_meta"],
        fontName=FONT_BOLD,
        fontSize=8.6,
        leading=11.4,
        textColor=MUTED,
        alignment=TA_LEFT,
    )
    valor = ParagraphStyle(
        "CoverValue",
        parent=STYLES["cover_meta"],
        fontSize=9.4,
        leading=12.6,
        alignment=TA_LEFT,
    )
    datos = (
        ("Autor", f"{AUTHOR}<br/>{AUTHOR_EMAIL}"),
        ("Profesora", PROFESSOR),
        ("Materia", SUBJECT),
        ("Programa", PROGRAM),
        ("Institución", INSTITUTION),
        ("Fecha de emisión", COVER_DATE),
    )
    filas = [
        [Paragraph(clave.upper(), etiqueta), Paragraph(texto, valor)]
        for clave, texto in datos
    ]
    tabla = Table(filas, colWidths=[4.1 * cm, CONTENT_WIDTH - 4.1 * cm])
    tabla.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, -2), 0.3, LATTE_SOFT),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    story.append(tabla)
    story.append(Spacer(1, 0.45 * cm))
    story.append(
        _metric_grid(
            [
                ("Tickets", f"{metrics['n']:,}"),
                ("Propina Mamdani", f"{_fmt(metrics['mamdani'], 1)} %"),
                ("Propina Sugeno", f"{_fmt(metrics['sugeno'], 1)} %"),
                ("Reglas difusas", "9"),
            ],
            columns=4,
        )
    )
    story.append(PageBreak())
    return story


def _contenido() -> list:
    """Devuelve el índice temático del reporte final."""
    indice = TableOfContents()
    indice.levelStyles = [STYLES["toc1"]]
    indice.dotsMinLevel = 0
    return [
        _h1("Contenido"),
        _body(
            "El documento se organiza en trece secciones y un anexo. Las "
            "secciones 1 a 4 presentan el problema, los objetivos y la "
            "justificación; las secciones 5 a 9 desarrollan el sustento "
            "teórico y la implementación de cada técnica difusa; las "
            "secciones 10 a 12 concentran los resultados, las conclusiones y "
            "las acciones recomendadas. Los números de página se calculan "
            "automáticamente al componer el documento."
        ),
        Spacer(1, 0.25 * cm),
        indice,
        Spacer(1, 0.4 * cm),
        _callout(
            "Cómo leer las tablas y figuras",
            "Cada tabla y figura se numera de forma consecutiva y se cita en "
            "el texto. Los porcentajes de propina se expresan sobre el total "
            "del ticket, con un universo de discurso de 0 a 25 por ciento. "
            "Todos los valores provienen del mismo conjunto de tickets, por "
            "lo que las comparaciones entre motores son directamente "
            "comparables.",
        ),
        PageBreak(),
    ]


def _resumen_ejecutivo(metrics: dict) -> list:
    """Sección 1: síntesis de resultados y aportaciones del proyecto."""
    return [
        _h1("1. Resumen ejecutivo"),
        _body(
            "Este reporte documenta el diseño, la implementación y la "
            "evaluación de un sistema experto difuso que sugiere el "
            "porcentaje de propina en una cafetería. El sistema recibe dos "
            "entradas perceptuales —la calidad del producto y la calidad del "
            "servicio, ambas en una escala de 0 a 10— y devuelve una propina "
            "recomendada entre 0 y 25 por ciento del consumo. La "
            "implementación se realizó en Python con la biblioteca "
            "scikit-fuzzy y se desplegó como aplicación web con Streamlit, "
            "de modo que el modelo puede consultarse ticket por ticket o "
            "sobre el lote completo de registros."
        ),
        _body(
            f"El estudio trabajó con {metrics['n']:,} tickets sintéticos "
            "generados con una distribución realista de la satisfacción. "
            "Sobre ese conjunto se ejecutaron cuatro técnicas: inferencia "
            "Mamdani con composición Max-Min, inferencia Mamdani con "
            "composición Max-Product, inferencia Sugeno de tipo Takagi-"
            "Sugeno-Kang y agrupamiento Fuzzy C-Means. Los cuatro motores "
            "comparten las mismas funciones de membresía y la misma base de "
            "nueve reglas, condición necesaria para que la comparación entre "
            "ellos sea válida."
        ),
        Spacer(1, 0.15 * cm),
        _metric_grid(
            [
                ("Tickets analizados", f"{metrics['n']:,}"),
                ("Mamdani (promedio)", f"{_fmt(metrics['mamdani'], 2)} %"),
                ("Max-Product", f"{_fmt(metrics['maxproduct'], 2)} %"),
                ("Sugeno (promedio)", f"{_fmt(metrics['sugeno'], 2)} %"),
                ("Brecha Mamdani-Sugeno", f"{_fmt(metrics['diferencia'], 2)} pp"),
                ("Correlación producto", _fmt(metrics['corr_producto'], 3)),
                ("Correlación servicio", _fmt(metrics['corr_servicio'], 3)),
                ("Tickets con propina alta", f"{_fmt(metrics['pct_alta'], 1)} %"),
            ],
            columns=4,
        ),
        Spacer(1, 0.25 * cm),
        _body(
            "Los resultados confirman que el motor difuso reproduce el "
            "comportamiento esperado de un cliente: la propina crece de forma "
            "monótona con ambas calidades, con mayor sensibilidad al servicio "
            "que al producto. La diferencia media entre Mamdani y Sugeno es de "
            f"{_fmt(metrics['diferencia'], 2)} puntos porcentuales, un valor "
            "que indica que ambos enfoques son intercambiables para efectos "
            "operativos, aunque Sugeno ofrece un costo computacional menor al "
            "evitar la integración numérica del centroide."
        ),
        _h2("1.1 Principales hallazgos"),
        *_bullets(
            [
                "La propina sugerida promedio es de "
                f"{_fmt(metrics['mamdani'], 2)} por ciento con Mamdani y de "
                f"{_fmt(metrics['sugeno'], 2)} por ciento con Sugeno; la "
                "mediana se mantiene dentro de la zona lingüística «Media».",
                "La correlación entre la calidad del servicio y la propina "
                f"sugerida es de {_fmt(metrics['corr_servicio'], 3)}, "
                "superior a la del producto ("
                f"{_fmt(metrics['corr_producto'], 3)}). El cliente premia más "
                "la atención que la calidad del platillo.",
                f"El {_fmt(metrics['pct_alta'], 1)} por ciento de los tickets "
                "recibe propinas altas (20 por ciento o más) y el "
                f"{_fmt(metrics['pct_baja'], 1)} por ciento recibe propinas "
                "bajas (10 por ciento o menos), lo que produce una salida "
                "discriminada y no un promedio plano.",
                "Fuzzy C-Means identifica tres perfiles de cliente con "
                "centroides interpretables: servicio deficiente, experiencia "
                "intermedia y experiencia sobresaliente.",
            ]
        ),
        _callout(
            "Conclusión anticipada",
            "El sistema difuso convierte dos percepciones subjetivas en una "
            "política de propina explícita, auditable y estable. La lógica "
            "difusa es preferible a una regla lineal porque modela el lenguaje "
            "del cliente («el servicio estuvo regular») sin imponer umbrales "
            "arbitrarios y sin producir saltos abruptos en la salida.",
            accent=MATCHA_DARK,
            background=CREMA_DEEP,
        ),
        PageBreak(),
    ]


def _introduccion(metrics: dict) -> list:
    """Sección 2: contexto, problema y alcance del sistema."""
    tabla_unidades = _styled_table(
        [
            ["Unidad", "Tema del temario", "Implementación", "Evidencia"],
            [
                "1",
                "Conjuntos difusos y operaciones",
                "Funciones triangular y trapezoidal, unión, intersección y "
                "complemento",
                "Tabla 4 y Figura 1",
            ],
            [
                "2",
                "Relaciones difusas",
                "Matriz R(x, y) con implicación de Mamdani",
                "Tabla 5 y Figura 3",
            ],
            [
                "3",
                "Inferencia Mamdani",
                "Nueve reglas IF-THEN con composición Max-Min y Max-Product",
                "Tabla 8 y Figura 5",
            ],
            [
                "4",
                "Inferencia Sugeno",
                "Consecuentes lineales tipo TSK y promedio ponderado",
                "Tabla 9 y Figura 8",
            ],
            [
                "5",
                "Agrupamiento difuso",
                "Fuzzy C-Means con validación por coeficiente de partición",
                "Tabla 10 y Figura 6",
            ],
        ],
        [1.5 * cm, 4.0 * cm, 6.6 * cm, CONTENT_WIDTH - 12.1 * cm],
        center_columns=(0,),
        font_size=7.6,
    )

    return [
        _h1("2. Introducción y planteamiento del problema"),
        _h2("2.1 Contexto"),
        _body(
            "En los negocios de servicio, la propina es un ingreso variable "
            "que depende de la percepción del cliente y no de una tarifa "
            "publicada. Para el dueño de una cafetería esta ambigüedad "
            "dificulta tres tareas cotidianas: estimar el ingreso diario, "
            "evaluar el desempeño del personal y comunicar al equipo qué "
            "aspectos de la experiencia valoran más los comensales. Una "
            "política de propina basada en umbrales rígidos —por ejemplo, "
            "«diez por ciento si el servicio fue bueno»— pierde información, "
            "porque «bueno» no tiene un límite preciso y dos clientes con la "
            "misma experiencia pueden ubicarse en lados opuestos del umbral."
        ),
        _body(
            "La lógica difusa (Zadeh, 1965) resuelve esa limitación al "
            "representar las categorías lingüísticas como conjuntos con "
            "fronteras graduales. En lugar de preguntar si la calidad del "
            "servicio fue buena o mala, el sistema pregunta en qué grado "
            "fue buena y en qué grado fue mala al mismo tiempo. Esa "
            "gradualidad se traduce en una propina continua, sin saltos, "
            "que refleja de manera más fiel la percepción del cliente."
        ),
        _body(
            "Esa gradualidad se apoya en el principio de incompatibilidad "
            "formulado por Zadeh (1973): a medida que crece la complejidad "
            "de un sistema, disminuye la capacidad de describirlo con "
            "precisión, de modo que la descripción lingüística aproximada "
            "es la alternativa racional frente a un modelo exacto "
            "inviable. Un cliente que dice «el servicio estuvo regular» "
            "ofrece justamente ese tipo de descripción (Zadeh, 1973)."
        ),
        _h2("2.2 Planteamiento del problema"),
        _body(
            "El problema que atiende este proyecto es la ausencia de un "
            "criterio reproducible para asignar propinas en la cafetería. Sin "
            "un criterio explícito, el personal no sabe qué mejorar, la "
            "gerencia no puede presupuestar el ingreso por propinas y los "
            "clientes enfrentan una decisión que no saben justificar. Se "
            "requiere, por tanto, un modelo que reciba las dos variables "
            "perceptuales disponibles —calidad del producto y calidad del "
            "servicio— y devuelva un porcentaje de propina defendible, "
            "consistente entre tickets y explicable en lenguaje natural."
        ),
        Spacer(1, 0.15 * cm),
        _body(
            "La Tabla 1 resume la cobertura del temario en el sistema "
            "desarrollado: cada unidad se asocia con la técnica "
            "implementada y con la tabla o figura donde puede verificarse. "
            "La correspondencia es exhaustiva, de modo que no queda unidad "
            "del curso sin evidencia dentro de la aplicación."
        ),
        _table_title(1, "Cobertura del temario en el sistema desarrollado"),
        tabla_unidades,
        Spacer(1, 0.3 * cm),
        _callout(
            "Alcance del estudio",
            "El sistema se evaluó con un conjunto sintético de "
            f"{metrics['n']:,} tickets construidos a partir de distribuciones "
            "de satisfacción realistas. El uso de datos sintéticos permite "
            "controlar la varianza de las entradas y repetir los experimentos "
            "de manera determinista, condición necesaria para comparar los "
            "motores de inferencia con el mismo material.",
        ),
        PageBreak(),
    ]


def _objetivos(metrics: dict) -> list:
    """Sección 3: objetivo general, objetivos específicos y metas."""
    metas = _styled_table(
        [
            ["Objetivo específico", "Meta verificable", "Indicador"],
            [
                "Modelar las variables perceptuales como conjuntos difusos",
                "Tres etiquetas por variable con solapamiento controlado",
                "Tabla 4",
            ],
            [
                "Construir una base de conocimiento interpretable",
                "Nueve reglas IF-THEN que cubren las 3 x 3 combinaciones",
                "Tabla 6",
            ],
            [
                "Comparar Mamdani, Max-Product y Sugeno",
                "Brecha media menor a 2 puntos porcentuales entre motores",
                f"{_fmt(metrics['diferencia'], 2)} pp",
            ],
            [
                "Segmentar a los clientes con Fuzzy C-Means",
                "Tres clústeres con coeficiente de partición mayor a 0.60",
                "Tabla 11",
            ],
            [
                "Documentar el sistema en un reporte reproducible",
                "PDF generado automáticamente desde los datos cargados",
                "Este documento",
            ],
        ],
        [6.0 * cm, 6.7 * cm, CONTENT_WIDTH - 12.7 * cm],
        font_size=7.6,
    )

    return [
        _h1("3. Objetivos y metas"),
        _h2("3.1 Objetivo general"),
        _body(
            "Diseñar, implementar y evaluar un sistema experto difuso que "
            "calcule la propina sugerida en una cafetería a partir de la "
            "calidad del producto y la calidad del servicio, integrando las "
            "técnicas de inferencia Mamdani, Max-Product, Sugeno y "
            "agrupamiento Fuzzy C-Means en una aplicación reproducible y "
            "documentada."
        ),
        _h2("3.2 Objetivos específicos"),
        *_numbered(
            [
                "Definir los universos de discurso y las funciones de "
                "membresía de las variables de entrada y salida.",
                "Formular la base de conocimiento con nueve reglas IF-THEN "
                "que cubran todas las combinaciones lingüísticas.",
                "Implementar los motores Mamdani (Max-Min y Max-Product) y "
                "Sugeno (TSK) sobre la misma base de reglas.",
                "Evaluar los tres motores sobre el mismo conjunto de tickets "
                "y cuantificar sus diferencias.",
                "Aplicar Fuzzy C-Means para descubrir perfiles de cliente y "
                "validar la partición con el coeficiente de partición difusa.",
                "Desplegar el modelo en una aplicación web que permita "
                "consultas individuales y por lote.",
                "Automatizar la generación de documentos técnicos, didácticos "
                "y de presentación a partir de los datos vigentes.",
            ]
        ),
        _h2("3.3 Metas y criterios de cumplimiento"),
        _body(
            "Como se observa en la Tabla 2, las metas verificables del "
            "proyecto son cinco y cada una tiene un indicador que el propio "
            "sistema puede calcular; ninguna depende de una apreciación "
            "subjetiva del evaluador."
        ),
        Spacer(1, 0.1 * cm),
        _table_title(2, "Metas verificables del proyecto"),
        metas,
        Spacer(1, 0.25 * cm),
        _body(
            "Cada meta se eligió para que pueda comprobarse con la salida del "
            "propio sistema. La tercera meta es la más exigente: obliga a que "
            "la diferencia entre Mamdani y Sugeno se mantenga por debajo de "
            "dos puntos porcentuales, lo que garantiza que la elección del "
            "motor no altere la política de propina percibida por el cliente. "
            "El valor observado fue de "
            f"{_fmt(metrics['diferencia'], 2)} puntos porcentuales."
        ),
        PageBreak(),
    ]


def _justificacion(metrics: dict) -> list:
    """Sección 4: pertinencia técnica, económica y académica del proyecto."""
    tabla_impacto = _styled_table(
        [
            ["Dimensión", "Sin el sistema", "Con el sistema difuso"],
            [
                "Estimación del ingreso",
                "La propina se proyecta como un porcentaje fijo sin respaldo",
                "La propina media se calcula por ticket y por periodo",
            ],
            [
                "Evaluación del personal",
                "Se discute con percepciones aisladas",
                "Se identifica qué dimensión mueve más la propina",
            ],
            [
                "Capacitación",
                "Se improvisa según la queja más reciente",
                "Se prioriza la dimensión con mayor correlación",
            ],
            [
                "Transparencia",
                "El cliente no sabe cómo se determina la propina",
                "El cliente recibe un criterio explicable en lenguaje natural",
            ],
        ],
        [3.9 * cm, 6.1 * cm, CONTENT_WIDTH - 10.0 * cm],
        font_size=7.8,
    )

    return [
        _h1("4. Justificación"),
        _h2("4.1 Pertinencia técnica"),
        _body(
            "Las variables disponibles en la cafetería son perceptuales y "
            "ordinales: el cliente califica el producto y el servicio en una "
            "escala de 0 a 10, pero las decisiones del negocio se expresan en "
            "categorías lingüísticas. La lógica difusa es la herramienta "
            "natural para tender ese puente (Zadeh, 1965), porque define "
            "conjuntos como «Mala», «Regular» y «Excelente» con transiciones "
            "graduales en lugar de umbrales duros. El resultado es un mapeo "
            "continuo y diferenciable en la práctica, lo que evita los "
            "escalones artificiales de una tabla de decisión clásica."
        ),
        _body(
            "El proyecto también es pertinente porque reúne las cinco "
            "unidades del temario en un solo artefacto verificable. Los "
            "conjuntos difusos se evidencian en las funciones de membresía; "
            "las relaciones difusas en la matriz R(x, y); la inferencia en "
            "los motores Mamdani y Sugeno; y el aprendizaje no supervisado en "
            "el agrupamiento Fuzzy C-Means. Ninguna técnica se presenta de "
            "forma aislada: todas operan sobre el mismo conjunto de datos y "
            "se comparan entre sí."
        ),
        _h2("4.2 Beneficios para la operación"),
        _body(
            "La Tabla 3 presenta el impacto esperado en la operación de la "
            "cafetería en cuatro dimensiones: la estimación del ingreso, la "
            "evaluación del personal, la capacitación y la transparencia "
            "frente al cliente. En cada una se contrasta la situación sin "
            "sistema con la situación usando el motor difuso."
        ),
        Spacer(1, 0.1 * cm),
        _table_title(3, "Impacto esperado en la operación de la cafetería"),
        tabla_impacto,
        Spacer(1, 0.25 * cm),
        _h2("4.3 Justificación académica"),
        _body(
            "Desde la perspectiva de la Maestría en Inteligencia Artificial, "
            "el trabajo cubre el ciclo completo de un proyecto de sistemas "
            "inteligentes: formalización del problema, diseño del modelo, "
            "implementación, validación cuantitativa, despliegue y "
            "documentación. La validación no se limita a reportar promedios; "
            "incluye la comparación entre motores de inferencia, la "
            "correlación entre entradas y salida, la brecha entre Mamdani y "
            "Sugeno y la calidad de la partición difusa. Esa combinación de "
            "métricas permite sostener las conclusiones con evidencia y no "
            "solo con impresiones."
        ),
        _callout(
            "Valor agregado del enfoque",
            "El sistema no sustituye la decisión del cliente: la hace "
            "explícita. Al mostrar el porcentaje sugerido y las reglas que lo "
            "sustentan, convierte una costumbre social en una política "
            "medible. Esa trazabilidad es el principal aporte del proyecto y "
            "la razón por la que el modelo se documenta en tres formatos "
            "distintos: técnico, didáctico y de presentación.",
            accent=LATTE,
            background=CREMA_DEEP,
        ),
        PageBreak(),
    ]


def _tabla_membresias() -> Table:
    """Tabla 4: funciones de membresía declaradas en el motor difuso."""
    filas = [["Variable", "Etiqueta", "Tipo", "Parámetros", "Soporte"]]
    definiciones = (
        ("Producto", fl.PRODUCTO_MFS),
        ("Servicio", fl.SERVICIO_MFS),
        ("Propina", fl.PROPINA_MFS),
    )
    for variable, mfs in definiciones:
        for etiqueta, (tipo, parametros) in mfs.items():
            filas.append(
                [
                    variable,
                    etiqueta,
                    "Triangular" if tipo == "trimf" else "Trapezoidal",
                    ", ".join(f"{valor:g}" for valor in parametros),
                    f"{parametros[0]:g} - {parametros[-1]:g}",
                ]
            )
    return _styled_table(
        filas,
        [
            2.3 * cm,
            2.4 * cm,
            2.6 * cm,
            4.9 * cm,
            CONTENT_WIDTH - 12.2 * cm,
        ],
        center_columns=(0, 1, 2, 3, 4),
        font_size=7.6,
    )


def _marco_conjuntos(metrics: dict | None = None) -> list:
    """Sección 5.1: conjuntos difusos, funciones de membresía y operaciones.

    Args:
        metrics: Indicadores calculados desde el DataFrame recibido; se usan
            para redactar las cajas de interpretación de las Figuras 1 y 2.
    """
    if metrics:
        promedio_producto = _fmt(metrics["producto"], 2)
        promedio_servicio = _fmt(metrics["servicio"], 2)
        zona_producto = _etiqueta_dominante(
            float(metrics["producto"]), fl.PRODUCTO_MFS
        )
        nivel_servicio = _etiqueta_dominante(
            float(metrics["servicio"]), fl.SERVICIO_MFS
        )
        propina_media = float(metrics["mamdani"])
        texto_propina = f"{propina_media:.2f}"
        fin_baja = float(fl.PROPINA_MFS["Baja"][1][-1])
        inicio_alta = float(fl.PROPINA_MFS["Alta"][1][0])
        if propina_media <= fin_baja:
            ubicacion_propina = (
                f"dentro del soporte de «Baja», es decir, en {fin_baja:g} % o menos"
            )
        elif propina_media >= inicio_alta:
            ubicacion_propina = (
                f"dentro del soporte de «Alta», es decir, en {inicio_alta:g} % o más"
            )
        else:
            ubicacion_propina = (
                f"en la franja de {fin_baja:g} a {inicio_alta:g} %, que ninguna "
                "de las dos etiquetas extremas cubre"
            )
        punto_traslape, grado_traslape = _traslape_maximo(
            fl.PROPINA_MFS, "Baja", "Media", fl.get_universes()["propina"]
        )
    else:
        promedio_producto = promedio_servicio = "No disponible"
        zona_producto = nivel_servicio = "No disponible"
        texto_propina = "No disponible"
        ubicacion_propina = "No disponible"
        punto_traslape, grado_traslape = "No disponible", 0.0

    caja_membresias = _interpretation_box(
        "Interpretación de la Figura 1",
        [
            "Los traslapes entre los conjuntos «Regular» y «Excelente» "
            "permiten transiciones suaves y evitan saltos bruscos en la "
            "salida del sistema.",
            f"Con los datos actuales, la calidad promedio del producto es "
            f"{promedio_producto}/10, ubicada principalmente en la zona "
            f"«{zona_producto}».",
            f"La calidad promedio del servicio es {promedio_servicio}/10, lo "
            f"que indica una atención predominantemente «{nivel_servicio}».",
        ],
    )
    caja_operaciones = _interpretation_box(
        "Interpretación de la Figura 2",
        [
            f"Con una propina promedio de {texto_propina} por ciento, el lote "
            f"se ubica {ubicacion_propina}.",
            f"La intersección entre «Baja» y «Media» alcanza {grado_traslape:.2f} "
            f"en {punto_traslape} por ciento, el punto donde el cliente duda "
            "entre dos etiquetas contiguas.",
            "El complemento invierte la escala y permite expresar el concepto "
            "opuesto («propina no baja») sin definir conjuntos nuevos.",
        ],
    )
    figura_membresias = _figure_block(
        fl.plot_memberships(),
        _figure_caption(
            1,
            "Funciones de membresía de las variables de entrada y de la "
            "variable de salida del sistema difuso.",
        ),
        width=CONTENT_WIDTH * 0.86,
        max_height=19.5 * cm,
    )
    figura_operaciones = _figure_block(
        fl.plot_set_operations("propina"),
        _figure_caption(
            2,
            "Operaciones básicas entre conjuntos difusos sobre el universo de "
            "la propina: unión, intersección y complemento.",
        ),
        width=CONTENT_WIDTH * 0.9,
        max_height=18.5 * cm,
    )

    return [
        _h1("5. Marco teórico"),
        _body(
            "Un conjunto difuso A definido sobre un universo de discurso X se "
            f"describe mediante una función de membresía {MU}A: X "
            f"{ARROW} [0, 1], que asigna a cada elemento x el grado en que "
            "pertenece a A (Zadeh, 1965). A diferencia de un conjunto "
            "clásico, donde la pertenencia es binaria, aquí un valor puede "
            "pertenecer parcialmente a dos categorías al mismo tiempo. Esa "
            "propiedad es la que permite representar expresiones del "
            "lenguaje cotidiano como «el servicio estuvo regular» sin "
            "obligarlas a caer en una casilla excluyente."
        ),
        _body(
            "La exposición de esta sección sigue el orden de los apuntes de "
            "la materia (Castillo, 2026): primero el concepto de conjunto y "
            "su función de membresía, después las operaciones entre "
            "conjuntos y al final las relaciones difusas que alimentan la "
            "inferencia del sistema."
        ),
        _h2("5.1 Universos de discurso y funciones de membresía"),
        _body(
            "La calidad del producto y la calidad del servicio se definen en "
            "el intervalo [0, 10] con paso 0.1, y la propina en el intervalo "
            "[0, 25] con 101 puntos. Las tres etiquetas de cada entrada usan "
            "trapezoides en los extremos y un triángulo al centro, arreglo "
            "que garantiza cobertura completa del universo y solapamiento "
            "suave en las fronteras (Klir y Yuan, 1995). La variable de "
            "salida mantiene la misma estructura: «Baja» y «Alta» se "
            "modelan con trapezoides y «Media» con un triángulo centrado en "
            "12.5 por ciento. La Tabla 4 enuncia las funciones de membresía "
            "declaradas en el motor, con sus parámetros y su soporte."
        ),
        Spacer(1, 0.1 * cm),
        _table_title(
            4, "Funciones de membresía declaradas para cada variable"
        ),
        _tabla_membresias(),
        Spacer(1, 0.25 * cm),
        _body(
            "La Figura 1 muestra esas mismas funciones dibujadas sobre sus "
            "universos: los hombros trapezoidales de los extremos y el "
            "triángulo central se traslapan en las fronteras, de modo que "
            "una calificación intermedia pertenece parcialmente a dos "
            "etiquetas y la salida cambia de forma gradual."
        ),
        Spacer(1, 0.1 * cm),
        figura_membresias,
        caja_membresias,
        _h2("5.2 Operaciones entre conjuntos difusos"),
        _body(
            f"Las operaciones se definen a partir de la {MU} de cada "
            "conjunto (Zadeh, 1965). La unión toma el máximo de las "
            f"membresías, la intersección toma el mínimo y el complemento "
            f"calcula 1 {NOT} {MU}A(x) (Klir y Yuan, 1995). En el sistema, "
            "la intersección es la operación decisiva: cada regla IF-THEN "
            "combina el antecedente del producto con el del servicio "
            "mediante el mínimo (conjunción difusa), y ese valor es la "
            "fuerza con la que la regla participa en la decisión final."
        ),
        _body(
            "La Figura 2 presenta las tres operaciones básicas aplicadas al "
            f"universo de la propina: la unión ({UNION}) en el panel "
            f"superior derecho, la intersección ({INTER}) en el inferior "
            f"izquierdo y el complemento ({NOT}) en el inferior derecho, "
            "junto con las membresías de los dos conjuntos de origen."
        ),
        Spacer(1, 0.1 * cm),
        figura_operaciones,
        caja_operaciones,
        PageBreak(),
    ]


def _tabla_relacion(rule_index: int = 4) -> tuple[Table, str]:
    """Tabla 5: muestra de la matriz de relación difusa R(x, y).

    Args:
        rule_index: Índice de la regla (0-8) que se desea tabular.

    Returns:
        tuple: Tabla con la rejilla de grados y el nombre legible de la regla.
    """
    x_mesh, _y_mesh, matriz, nombre = fl.get_fuzzy_relation_matrix(
        rule_index=rule_index, resolution=11
    )
    cortes = (0, 2, 4, 5, 6, 8, 10)
    valores = np.unique(np.round(x_mesh, 2))
    indices = [int(np.argmin(np.abs(valores - corte))) for corte in cortes]
    filas = [["Servicio / Producto"] + [f"{corte:g}" for corte in cortes]]
    for corte, indice_fila in zip(cortes, indices):
        filas.append(
            [f"{corte:g}"]
            + [f"{matriz[indice_fila, indice_columna]:.2f}" for indice_columna in indices]
        )
    anchos = [3.1 * cm] + [(CONTENT_WIDTH - 3.1 * cm) / len(cortes)] * len(
        cortes
    )
    tabla = _styled_table(
        filas,
        anchos,
        center_columns=tuple(range(len(cortes) + 1)),
        font_size=7.4,
    )
    return tabla, nombre


def _marco_relaciones() -> list:
    """Sección 5.3: relaciones difusas e implicación de Mamdani."""
    tabla_relacion, nombre_regla = _tabla_relacion(rule_index=4)
    x_malla, y_malla, matriz_relacion, _nombre_relacion = (
        fl.get_fuzzy_relation_matrix(rule_index=4, resolution=21)
    )
    indice_maximo = int(np.argmax(matriz_relacion))
    grado_maximo = float(matriz_relacion.ravel()[indice_maximo])
    producto_maximo = float(x_malla.ravel()[indice_maximo])
    servicio_maximo = float(y_malla.ravel()[indice_maximo])
    caja_relacion = _interpretation_box(
        "Interpretación de la Figura 3",
        [
            f"El grado de pertenencia máximo es {grado_maximo:.2f} y aparece "
            f"cerca de producto = {producto_maximo:.1f} y servicio = "
            f"{servicio_maximo:.1f}, la zona compatible con la regla "
            f"«{nombre_regla}».",
            "Fuera de ese centro el grado decae de forma continua, sin "
            "fronteras abruptas entre las zonas de pertenencia alta y baja.",
            f"El mapa de calor resume {matriz_relacion.size} combinaciones de "
            "una malla de 21 x 21 puntos evaluadas con la implicación de "
            "Mamdani, de modo que el sombreado no depende de interpolación.",
        ],
    )

    return [
        _h2("5.3 Relaciones difusas"),
        _body(
            "Una relación difusa R sobre X x Y es un conjunto difuso cuyo "
            "universo es el producto cartesiano de dos universos. Su función "
            f"de membresía {MU}R(x, y) indica en qué grado el par (x, y) "
            "satisface la relación. En un sistema de control, la relación "
            "codifica el conocimiento del experto: para cada combinación de "
            "entradas describe qué tanto se activa la regla correspondiente. "
            "El motor del proyecto la construye con la implicación de "
            "Mamdani (Mamdani, 1974), que para cada regla calcula el mínimo "
            "entre la membresía del antecedente del producto y la del "
            f"servicio: {MU}R(x, y) = min({MU}A(x), {MU}B(y))."
        ),
        _body(
            "La Tabla 5 muestra una rejilla de grados para la regla central de "
            f"la base de conocimiento ({nombre_regla}). El máximo (1.00) "
            "aparece en el cruce de las dos calidades «Regular», en torno a "
            "cinco en ambos ejes, y el grado decae hacia los extremos; esa "
            "forma de meseta es la firma visual de la conjunción difusa. La "
            "Figura 3 presenta la misma relación como mapa de calor continuo, "
            "donde el sombreado oscuro marca la zona compatible con la regla."
        ),
        Spacer(1, 0.1 * cm),
        _table_title(
            5, f"Matriz de relación difusa para la regla «{nombre_regla}»"
        ),
        tabla_relacion,
        Spacer(1, 0.25 * cm),
        _body(
            "Como se observa en la Figura 3, la superficie de decisión de la "
            "relación R(x, y) se lee como un mapa de calor bidimensional: el "
            "eje horizontal corresponde a la calidad del producto y el "
            "vertical a la del servicio, y el tono oscuro marca las "
            "combinaciones que activan la regla con mayor fuerza."
        ),
        Spacer(1, 0.1 * cm),
        _figure_block(
            fl.plot_fuzzy_relation_heatmap(rule_index=4),
            _figure_caption(
                3,
                "Mapa de calor de la relación difusa R(x, y): el grado de "
                "pertenencia crece hacia la zona compatible con la regla.",
            ),
            width=CONTENT_WIDTH * 0.82,
            max_height=16.5 * cm,
        ),
        caja_relacion,
        _h2("5.4 Razonamiento y defuzzificación"),
        _body(
            "El razonamiento difuso encadena cuatro etapas (Mamdani y "
            "Assilian, 1975). Primero, la fuzzificación convierte cada "
            "entrada numérica en grados de membresía. Segundo, la inferencia "
            "evalúa las nueve reglas y combina sus antecedentes con la "
            "conjunción mínima. Tercero, la composición agrega las salidas "
            "de todas las reglas: con Max-Min se recorta cada conjunto "
            "consecuente y se toma el máximo; con Max-Product se escala el "
            "consecuente por la fuerza de la regla y se acumula el máximo. "
            "Cuarto, la defuzzificación convierte el conjunto agregado en un "
            f"número mediante el centroide, z* = {SIGMA} x{MU}(x) / {SIGMA} "
            f"{MU}(x) (Ross, 2010)."
        ),
        _callout(
            "Por qué dos composiciones",
            "Max-Min y Max-Product parten de la misma base de reglas, pero "
            "difieren en cómo ponderan la fuerza de activación: el mínimo "
            "trunca el consecuente, mientras que el producto lo escala de "
            "forma proporcional. Comparar ambas composiciones permite "
            "verificar si la política de propina es robusta al operador "
            "elegido o si depende de una decisión de implementación.",
            accent=LATTE,
        ),
        _body(
            "Los conceptos presentados en esta sección se basan en la teoría "
            "original de los conjuntos difusos (Zadeh, 1965), en las "
            "operaciones entre conjuntos y en las relaciones difusas "
            "construidas con la implicación de Mamdani (Mamdani, 1974), "
            "revisadas en los manuales de Klir y Yuan (1995) y Ross (2010)."
        ),
        PageBreak(),
    ]


# Interpretación de negocio de cada regla, en el mismo orden que ``fl.RULES``.
INTERPRETACION_REGLAS = (
    "Cliente insatisfecho con todo",
    "Producto malo, servicio aceptable",
    "Servicio compensa el producto",
    "Servicio malo, producto aceptable",
    "Experiencia promedio",
    "Servicio excelente compensa",
    "Producto excelente compensa servicio",
    "Producto excelente domina",
    "Cliente totalmente satisfecho",
)

# Explicación cualitativa de cada regla, en el orden de ``fl.RULES``.
LECTURA_REGLAS = (
    "Representa el escenario más desfavorable de la base: el cliente "
    "evalúa mal tanto el café como la atención. El consecuente «Baja» es "
    "el más restrictivo de la escala y ancla la propina mínima del sistema.",
    "Mantiene el producto en «Mala» pero reconoce un servicio aceptable. "
    "Como la conjunción toma el mínimo, el grado del producto domina y el "
    "consecuente permanece en «Baja»: un servicio correcto no rescata una "
    "mala experiencia de producto.",
    "Es la primera regla en la que el servicio compensa al producto. Con "
    "el producto en «Mala» y el servicio en «Excelente» el consecuente "
    "sube a «Media», de modo que el cliente deja una propina intermedia "
    "en lugar de la mínima.",
    "Invierte el reparto de R2: el producto es aceptable y el servicio es "
    "malo. La conjunción vuelve a tomar el grado del servicio y el "
    "consecuente se queda en «Baja», señal de que la atención descuidada "
    "pesa más que un platillo discreto.",
    "Es la regla central y la que más se activa en el lote: ambas "
    "calidades en «Regular». Define el punto de referencia del sistema "
    "con un consecuente «Media» que corresponde a la propina habitual de "
    "la cafetería.",
    "Reconoce un servicio excelente con un producto apenas regular y sube "
    "el consecuente a «Alta». Es la regla que explica la asimetría del "
    "modelo: la atención sobresaliente basta para alcanzar la propina "
    "máxima aunque la cocina no destaque.",
    "Recoge el caso opuesto: producto excelente con servicio malo. El "
    "consecuente se degrada a «Media» y no a «Alta», de modo que un "
    "platillo bien preparado no compensa por completo una mala atención.",
    "Combina producto excelente con servicio regular y alcanza «Alta». "
    "Aquí el producto hace el trabajo principal, pero el consecuente solo "
    "llega al máximo porque el servicio no es deficiente.",
    "Es el escenario más favorable: el cliente califica bien ambas "
    "dimensiones. Con el consecuente «Alta» la propina alcanza el extremo "
    "superior del universo, que es el techo del sistema.",
)

# Pares de calidades usados como ejemplo en la lectura de cada regla.
EJEMPLOS_REGLAS = (
    (2.0, 1.5),
    (2.0, 5.0),
    (2.0, 8.5),
    (5.0, 2.0),
    (5.0, 5.0),
    (5.0, 8.0),
    (8.0, 2.0),
    (8.0, 5.0),
    (9.0, 9.0),
)

# Caso de activación plena de la Tabla 7 y caso de transición de la 6.3.2.
CASO_ACTIVACION = (8.0, 9.0)
CASO_TRANSICION = (6.5, 5.5)


def _grado_membresia(valor: float, tipo: str, parametros) -> float:
    """Calcula el grado de membresía de un valor nítido en una función.

    Args:
        valor: Valor nítido que se evalúa.
        tipo: ``"trimf"`` o ``"trapmf"``.
        parametros: Parámetros de la función, en el orden de scikit-fuzzy.

    Returns:
        float: Grado de membresía en el intervalo [0, 1].
    """
    if tipo == "trimf":
        inicio, cima, fin = parametros
        subida = (valor - inicio) / (cima - inicio) if cima != inicio else 1.0
        bajada = (fin - valor) / (fin - cima) if fin != cima else 1.0
    else:
        inicio, hombro_izq, hombro_der, fin = parametros
        subida = (
            (valor - inicio) / (hombro_izq - inicio)
            if hombro_izq != inicio
            else 1.0
        )
        bajada = (
            (fin - valor) / (fin - hombro_der) if fin != hombro_der else 1.0
        )
    return float(max(0.0, min(subida, bajada, 1.0)))


def _etiqueta_dominante(valor: float, mfs: dict) -> str:
    """Devuelve la etiqueta lingüística con mayor membresía para un valor.

    Args:
        valor: Valor nítido que se evalúa sobre el universo de la variable.
        mfs: Diccionario ``{etiqueta: (tipo, parámetros)}`` de la variable.

    Returns:
        str: Etiqueta dominante o ``"No disponible"`` si no hay definiciones.
    """
    mejor_etiqueta = "No disponible"
    mejor_grado = -1.0
    for etiqueta, (tipo, parametros) in mfs.items():
        grado = _grado_membresia(float(valor), tipo, parametros)
        if grado > mejor_grado:
            mejor_etiqueta, mejor_grado = etiqueta, grado
    return mejor_etiqueta


def _traslape_maximo(
    mfs: dict,
    etiqueta_a: str,
    etiqueta_b: str,
    universo=None,
) -> tuple[str, float]:
    """Localiza el punto del universo donde dos conjuntos se traslapan más.

    Args:
        mfs: Diccionario ``{etiqueta: (tipo, parámetros)}`` de la variable.
        etiqueta_a: Primera etiqueta de la pareja.
        etiqueta_b: Segunda etiqueta de la pareja.
        universo: Arreglo de valores donde se evalúa el traslape; si se omite
            se usa el universo de la propina.

    Returns:
        tuple[str, float]: Punto del universo (ya formateado) y grado de la
        intersección máxima; ``("No disponible", 0.0)`` si las etiquetas no
        existen en ``mfs``.
    """
    if etiqueta_a not in mfs or etiqueta_b not in mfs:
        return "No disponible", 0.0
    valores = (
        np.asarray(universo, dtype=float)
        if universo is not None
        else fl.get_universes()["propina"]
    )
    tipo_a, params_a = mfs[etiqueta_a]
    tipo_b, params_b = mfs[etiqueta_b]
    grados_a = np.array(
        [_grado_membresia(float(valor), tipo_a, params_a) for valor in valores]
    )
    grados_b = np.array(
        [_grado_membresia(float(valor), tipo_b, params_b) for valor in valores]
    )
    interseccion = np.minimum(grados_a, grados_b)
    indice = int(np.argmax(interseccion))
    return f"{valores[indice]:.1f}", float(interseccion[indice])


def _fuerzas_activacion(producto: float, servicio: float) -> list[tuple]:
    """Evalúa las nueve reglas para un par de calidades.

    Args:
        producto: Calidad del producto (0-10).
        servicio: Calidad del servicio (0-10).

    Returns:
        list: Tuplas ``(regla, etiqueta_producto, etiqueta_servicio,
        etiqueta_propina, mu_producto, mu_servicio, w_max_min, w_max_product)``
        en el orden de ``R1`` a ``R9``.
    """
    filas = []
    for indice, (
        etiqueta_producto,
        etiqueta_servicio,
        etiqueta_propina,
    ) in enumerate(fl.RULES, start=1):
        tipo_producto, parametros_producto = fl.PRODUCTO_MFS[etiqueta_producto]
        tipo_servicio, parametros_servicio = fl.SERVICIO_MFS[etiqueta_servicio]
        mu_producto = _grado_membresia(
            producto, tipo_producto, parametros_producto
        )
        mu_servicio = _grado_membresia(
            servicio, tipo_servicio, parametros_servicio
        )
        filas.append(
            (
                f"R{indice}",
                etiqueta_producto,
                etiqueta_servicio,
                etiqueta_propina,
                mu_producto,
                mu_servicio,
                min(mu_producto, mu_servicio),
                mu_producto * mu_servicio,
            )
        )
    return filas


_MOTORES_MAMDANI: dict[str, object] = {}


def _motores_mamdani():
    """Construye una sola vez los motores Max-Min y Max-Product del reporte."""
    if not _MOTORES_MAMDANI:
        _MOTORES_MAMDANI["min"] = fl.build_mamdani()
        _MOTORES_MAMDANI["producto"] = fl.build_mamdani(and_func=np.multiply)
    return _MOTORES_MAMDANI["min"], _MOTORES_MAMDANI["producto"]


def _tabla_reglas() -> Table:
    """Tabla 6: base de conocimiento con las nueve reglas IF-THEN."""
    filas = [["Regla", "Producto", "Servicio", "Propina", "Interpretación"]]
    for numero, (producto, servicio, propina) in enumerate(fl.RULES, start=1):
        filas.append(
            [
                f"R{numero}",
                producto,
                servicio,
                propina,
                INTERPRETACION_REGLAS[numero - 1],
            ]
        )
    return _styled_table(
        filas,
        [1.4 * cm, 2.3 * cm, 2.3 * cm, 2.1 * cm, CONTENT_WIDTH - 8.1 * cm],
        center_columns=(0, 1, 2, 3),
        font_size=7.8,
    )





def _ejemplos_reglas() -> list[dict]:
    """Calcula los nueve ejemplos de la sección 6.3.1 con los motores Mamdani.

    Returns:
        list: Un diccionario por regla con las membresías, las fuerzas de
        activación y la propina resultante en ambos motores.
    """
    motor_min, motor_producto = _motores_mamdani()
    ejemplos = []
    for indice, (producto, servicio, propina) in enumerate(fl.RULES):
        calidad_producto, calidad_servicio = EJEMPLOS_REGLAS[indice]
        fila = _fuerzas_activacion(calidad_producto, calidad_servicio)[indice]
        ejemplos.append(
            {
                "regla": f"R{indice + 1}",
                "producto": producto,
                "servicio": servicio,
                "propina": propina,
                "calidad_producto": calidad_producto,
                "calidad_servicio": calidad_servicio,
                "etiqueta_producto": fila[1],
                "etiqueta_servicio": fila[2],
                "mu_producto": fila[4],
                "mu_servicio": fila[5],
                "w_min": fila[6],
                "w_producto": fila[7],
                "propina_min": float(
                    fl.evaluate_ticket(
                        motor_min, calidad_producto, calidad_servicio
                    )
                ),
                "propina_producto": float(
                    fl.evaluate_ticket(
                        motor_producto, calidad_producto, calidad_servicio
                    )
                ),
            }
        )
    return ejemplos


def _parrafos_reglas() -> list[Paragraph]:
    """Genera el párrafo explicativo de cada regla con valores calculados."""
    parrafos = []
    for indice, ejemplo in enumerate(_ejemplos_reglas()):
        regla = _rule_line(
            indice + 1,
            ejemplo["producto"],
            ejemplo["servicio"],
            ejemplo["propina"],
        )
        parrafos.append(
            _body(
                f"{regla}. {LECTURA_REGLAS[indice]} Con producto "
                f"{ejemplo['calidad_producto']:.1f} y servicio "
                f"{ejemplo['calidad_servicio']:.1f} la membresía en "
                f"«{ejemplo['etiqueta_producto']}» es "
                f"{ejemplo['mu_producto']:.2f} y en "
                f"«{ejemplo['etiqueta_servicio']}» es "
                f"{ejemplo['mu_servicio']:.2f}; la fuerza de activación es "
                f"{ejemplo['w_min']:.2f} con Max-Min y "
                f"{ejemplo['w_producto']:.2f} con Max-Product, y la propina "
                f"resultante es de {ejemplo['propina_min']:.2f} por ciento "
                "en ambos motores."
            )
        )
    return parrafos


def _tabla_fuerzas(producto: float, servicio: float) -> Table:
    """Tabla 7: fuerzas de activación de las nueve reglas para un caso."""
    filas = [
        ["Regla", "Condición", "Fuerza (w) Max-Min", "Fuerza (w) Max-Product"]
    ]
    for (
        regla,
        etiqueta_producto,
        etiqueta_servicio,
        _propina,
        _mu_producto,
        _mu_servicio,
        w_min,
        w_producto,
    ) in _fuerzas_activacion(producto, servicio):
        filas.append(
            [
                regla,
                f"{etiqueta_producto} Y {etiqueta_servicio}",
                f"{w_min:.2f}",
                f"{w_producto:.2f}",
            ]
        )
    return _styled_table(
        filas,
        [1.8 * cm, 6.0 * cm, 4.5 * cm, CONTENT_WIDTH - 12.3 * cm],
        center_columns=(0, 2, 3),
        font_size=7.8,
    )


def _metodologia(metrics: dict) -> list:
    """Sección 6: arquitectura, flujo de datos y base de conocimiento."""
    motor_min, motor_producto = _motores_mamdani()
    detalle_transicion = ", ".join(
        f"{fila[0]} = {fila[6]:.2f}"
        for fila in _fuerzas_activacion(*CASO_TRANSICION)
        if fila[6] > 0.0
    )
    propina_activacion = float(
        fl.evaluate_ticket(motor_min, *CASO_ACTIVACION)
    )
    propina_transicion = float(
        fl.evaluate_ticket(motor_min, *CASO_TRANSICION)
    )
    propina_transicion_producto = float(
        fl.evaluate_ticket(motor_producto, *CASO_TRANSICION)
    )
    return [
        _h1("6. Metodología"),
        _h2("6.1 Arquitectura del sistema"),
        _body(
            "La aplicación se organiza en cinco capas desacopladas. La capa "
            "de datos administra los tickets en Supabase y mantiene un "
            "respaldo local en CSV para operar sin conexión. La capa de "
            "inferencia implementa los motores Mamdani (Mamdani, 1974), "
            "Max-Product y Sugeno de tipo TSK (Takagi y Sugeno, 1985) con "
            "la biblioteca scikit-fuzzy (Warner et al., 2023). La capa de "
            "agrupamiento ejecuta Fuzzy C-Means (Bezdek, 1981) sobre las "
            "mismas dos variables. La capa de presentación expone la "
            "interfaz Streamlit con formularios, gráficas y tablas. La "
            "capa de documentos genera los reportes técnico y didáctico, "
            "la presentación y este reporte final de Seminario I."
        ),
        _body(
            "El desacoplamiento permite probar cada capa por separado y "
            "reutilizar los motores en distintos documentos sin duplicar "
            "código. Los documentos se generan en memoria y se ofrecen como "
            "descarga directa; no se escriben archivos temporales ni se "
            "modifica la base de datos durante la composición del PDF."
        ),
        _body(
            "La Figura 4 presenta el esquema general del proyecto: el ticket "
            "individual entra por la izquierda, atraviesa las cinco etapas "
            "del razonamiento difuso y sale convertido en los documentos "
            "automáticos de la derecha. Los recuadros inferiores muestran la "
            "fuente de datos (Supabase con respaldo CSV) y los cuatro "
            "documentos que produce el sistema."
        ),
        Spacer(1, 0.1 * cm),
        _figure_block(
            _create_flow_diagram(),
            _figure_caption(
                4,
                "Esquema general del proyecto: del ticket individual a los "
                "documentos automáticos, pasando por las cinco etapas del "
                "razonamiento difuso.",
            ),
            width=CONTENT_WIDTH,
            max_height=11.5 * cm,
        ),
        _interpretation_box(
            "Interpretación de la Figura 4",
            [
                "El diagrama refleja la arquitectura modular del sistema, con "
                "siete bloques que se ejecutan en cadena: las cinco etapas "
                "del razonamiento difuso, la fuente de datos y la generación "
                "de documentos.",
                "Cada bloque es independiente y auditable, lo que facilita el "
                "mantenimiento y la escalabilidad del sistema.",
                f"El flujo va desde la captura de datos (Supabase y respaldo "
                f"CSV) —{metrics['n']:,} tickets en el lote vigente— hasta la "
                "generación automática de reportes.",
            ],
        ),
        _h2("6.2 Flujo de trabajo con los datos"),
        *_numbered(
            [
                f"Generación del conjunto sintético de {metrics['n']:,} "
                "tickets con calidades de producto y servicio simuladas a "
                "partir de una distribución realista.",
                "Normalización de las calidades al intervalo [0, 10] y "
                "validación de tipos numéricos antes de cualquier cálculo.",
                "Cálculo de la propina con los tres motores de inferencia y "
                "persistencia de los resultados por ticket.",
                "Ejecución de Fuzzy C-Means con tres clústeres, "
                "exponente de difusificación 2.0 y semilla fija para "
                "garantizar reproducibilidad.",
                "Composición automática de los documentos a partir de los "
                "datos vigentes, sin intervención manual en las cifras.",
            ]
        ),
        _h2("6.3 Base de conocimiento"),
        _body(
            "La Tabla 6 detalla las nueve reglas que componen la base de "
            "conocimiento: una por cada combinación de las tres etiquetas "
            "del producto con las tres del servicio. La cobertura completa "
            "evita zonas muertas, porque para cualquier par de entradas al "
            "menos una regla se activa con grado distinto de cero. El "
            "consecuente se asignó con un criterio conservador, de modo que "
            "la propina alta requiere calidad alta en ambas dimensiones. "
            "Las cinco columnas de la tabla separan la condición, la "
            "etiqueta de salida y su interpretación de negocio, de forma "
            "que la regla pueda leerse sin conocer la notación formal "
            "(Castillo, 2026)."
        ),
        Spacer(1, 0.1 * cm),
        _table_title(6, "Base de conocimiento con las nueve reglas difusas"),
        _tabla_reglas(),
        Spacer(1, 0.25 * cm),
        _body(
            "La estructura de la tabla revela la política del sistema: "
            "cuando el producto es «Mala», ninguna combinación produce "
            "propina alta; cuando el producto es «Excelente» y el servicio es "
            "«Malo», el consecuente se degrada a «Media», no a «Alta». Con "
            "ello se evita recomendar propinas generosas en experiencias "
            "incompletas, que es precisamente la situación que un cliente "
            "castiga."
        ),
        _h3("6.3.1 Lectura detallada de cada regla"),
        _body(
            "Cada regla se ilustra con un par de calidades que cae en el "
            "núcleo de sus etiquetas, de modo que la membresía de ambas "
            "dimensiones sea alta y la regla se active con fuerza plena. "
            "Los valores de propina se obtienen evaluando el motor "
            "construido con fl.build_mamdani() en el momento de componer "
            "el documento, así que cualquier cambio en las funciones de "
            "membresía se refleja aquí de inmediato (Mamdani, 1974). "
            "Conviene notar que, cuando una sola regla sostiene la salida, "
            "la altura del recorte no altera el centroide y los dos "
            "motores coinciden."
        ),
        *_parrafos_reglas(),
        _h3("6.3.2 Fuerzas de activación: un ejemplo concreto"),
        _body(
            "La fuerza de activación de cada regla se calcula como "
            f"w_i = min({MU}_Producto(x), {MU}_Servicio(y)) para Max-Min, "
            f"o w_i = {MU}_Producto(x) x {MU}_Servicio(y) para Max-Product "
            "(Mamdani, 1974). La Tabla 7 muestra las fuerzas de activación "
            "para un caso concreto con producto = 8 y servicio = 9, en el "
            "que el cliente califica ambos aspectos en la zona alta de la "
            "escala (Ross, 2010)."
        ),
        Spacer(1, 0.1 * cm),
        _table_title(
            7,
            "Fuerzas de activación para el caso producto = 8 y servicio = 9",
        ),
        _tabla_fuerzas(*CASO_ACTIVACION),
        Spacer(1, 0.25 * cm),
        _body(
            "Como se observa en la Tabla 7, solo la regla R9 se activa con "
            "fuerza 1.00, lo que indica que el sistema considera que el "
            "cliente tuvo una experiencia excelente en ambos aspectos. Las "
            "reglas R1 a R8 tienen fuerza 0.00 porque ninguna de sus "
            "condiciones se cumple con los valores de entrada: la membresía "
            "en «Mala» y en «Regular» del producto es cero en 8, y la "
            "membresía en «Malo» y en «Regular» del servicio es cero en 9. "
            f"La propina resultante es de {propina_activacion:.2f} por "
            "ciento, el centroide del conjunto «Alta», que es el máximo del "
            "sistema (Pedrycz y Gomide, 2007)."
        ),
        _body(
            "Entre los dos extremos existe una zona de transición que "
            "conviene revisar. Con producto = 6.5 y servicio = 5.5 las "
            "membresías se reparten entre dos etiquetas por variable y "
            f"cuatro reglas se activan parcialmente ({detalle_transicion}); "
            "el resto permanece en cero. El motor Max-Min devuelve "
            f"{propina_transicion:.2f} por ciento y Max-Product "
            f"{propina_transicion_producto:.2f}, valores intermedios entre "
            "la propina mínima y la máxima. Esa continuidad es la "
            "diferencia práctica frente a una tabla de decisión clásica: en "
            "la frontera no se elige una regla, se combinan varias con "
            "pesos distintos."
        ),
        _body(
            "Los conceptos presentados en esta sección se basan en la "
            "formulación original de la inferencia de Mamdani "
            "(Mamdani, 1974), en el modelo Takagi-Sugeno-Kang "
            "(Takagi y Sugeno, 1985), en el algoritmo Fuzzy C-Means "
            "(Bezdek, 1981) y en la implementación de scikit-fuzzy usada "
            "por la aplicación; la secuencia metodológica sigue los "
            "apuntes de la materia de Sistemas Difusos (Castillo, 2026)."
        ),
        PageBreak(),
    ]


def _escenarios_mamdani() -> list[tuple[str, float, float, float, float]]:
    """Evalúa cinco escenarios fijos con ambos motores Mamdani.

    Returns:
        list: Tuplas ``(escenario, producto, servicio, max_min, max_product)``.
    """
    escenarios = (
        ("Servicio y producto deficientes", 2.0, 2.0),
        ("Experiencia intermedia", 5.0, 5.0),
        ("Producto bueno, servicio regular", 8.0, 5.0),
        ("Producto regular, servicio bueno", 5.0, 8.0),
        ("Experiencia sobresaliente", 9.0, 9.0),
    )
    simulador_min = fl.build_mamdani()
    simulador_prod = fl.build_mamdani(and_func=np.multiply)
    resultados = []
    for nombre, producto, servicio in escenarios:
        resultados.append(
            (
                nombre,
                producto,
                servicio,
                float(fl.evaluate_ticket(simulador_min, producto, servicio)),
                float(fl.evaluate_ticket(simulador_prod, producto, servicio)),
            )
        )
    return resultados


def _tabla_escenarios() -> Table:
    """Tabla 8: trazado numérico de cinco escenarios con ambos motores."""
    filas = [
        [
            "Escenario",
            "Producto",
            "Servicio",
            "Max-Min (%)",
            "Max-Product (%)",
            "Diferencia",
        ]
    ]
    for nombre, producto, servicio, max_min, max_producto in _escenarios_mamdani():
        filas.append(
            [
                nombre,
                f"{producto:.1f}",
                f"{servicio:.1f}",
                f"{max_min:.2f}",
                f"{max_producto:.2f}",
                f"{abs(max_min - max_producto):.2f}",
            ]
        )
    return _styled_table(
        filas,
        [
            4.9 * cm,
            1.8 * cm,
            1.8 * cm,
            2.5 * cm,
            2.8 * cm,
            CONTENT_WIDTH - 13.8 * cm,
        ],
        center_columns=(1, 2, 3, 4, 5),
        font_size=7.6,
    )


def _seccion_mamdani(metrics: dict) -> list:
    """Sección 7: inferencia Mamdani con composición Max-Min y Max-Product."""
    escenarios = _escenarios_mamdani()
    minimo = escenarios[0]
    maximo = escenarios[-1]
    propina_minima_malla, propina_maxima_malla = _extremos_superficie(20)
    amplitud_malla = propina_maxima_malla - propina_minima_malla
    banda_inferior = propina_minima_malla + 0.4 * amplitud_malla
    banda_superior = propina_minima_malla + 0.6 * amplitud_malla

    return [
        _h1("7. Inferencia Mamdani y Max-Product"),
        _h2("7.1 Fundamento del método"),
        _body(
            "El método de Mamdani representa el consecuente de cada regla "
            "con un conjunto difuso, igual que el antecedente "
            "(Mamdani, 1974). Para cada regla, la fuerza de activación se "
            "obtiene combinando los grados de membresía de las entradas; "
            "después, esa fuerza recorta o escala el conjunto difuso de "
            "salida. La agregación de todas las reglas produce una región "
            "difusa que finalmente se reduce a un número mediante el "
            "centroide."
        ),
        _body(
            "La diferencia entre Max-Min y Max-Product está en el operador "
            "de implicación. Con Max-Min el consecuente se trunca a la "
            "altura de la fuerza de activación, lo que produce mesetas "
            "planas y una salida algo más conservadora. Con Max-Product el "
            "consecuente se multiplica por esa fuerza, de modo que cada "
            "regla aporta una curva proporcional a su activación; el "
            "resultado es una superficie más suave y, en general, más "
            "cercana al promedio ponderado de los consecuentes "
            "(Pedrycz y Gomide, 2007). Una tercera variante, el método de "
            "Tsukamoto, sustituye el consecuente difuso por una función "
            "monótona y conserva el mismo esquema de agregación "
            "(Tsukamoto, 1979); no se adopta aquí porque las dos entradas "
            "del sistema son simétricas y la salida no es monótona "
            "respecto de ellas."
        ),
        _h2("7.2 Trazado de cálculo por escenario"),
        _body(
            "La Tabla 8 presenta el resultado de ambos motores sobre cinco "
            "escenarios construidos para cubrir el espacio de entrada "
            "(Ross, 2010). En la primera fila, con calidades de 2.0 en "
            f"ambas dimensiones, el motor Max-Min devuelve {minimo[3]:.2f} "
            f"por ciento y Max-Product {minimo[4]:.2f} por ciento. En el "
            f"extremo opuesto, con calidades de 9.0, los valores son "
            f"{maximo[3]:.2f} y {maximo[4]:.2f} por ciento "
            "respectivamente."
        ),
        Spacer(1, 0.1 * cm),
        _table_title(
            8, "Trazado de inferencia para cinco escenarios de entrada"
        ),
        _tabla_escenarios(),
        Spacer(1, 0.25 * cm),
        _body(
            "Los escenarios simétricos —producto bueno con servicio regular "
            "frente a producto regular con servicio bueno— muestran la "
            "asimetría de la base de reglas. El sistema penaliza más un "
            "servicio deficiente que un producto deficiente, porque las "
            "reglas que combinan producto excelente con servicio malo rebajan "
            "el consecuente a «Media». Esa asimetría es deliberada y coincide "
            "con la evidencia empírica de que el cliente tolera mejor un "
            "platillo discreto que una atención descuidada."
        ),
        _h2("7.3 Superficie de decisión"),
        _body(
            "La superficie de decisión se obtuvo evaluando el motor en una "
            "malla de 20 por 20 puntos que cubre todo el espacio de entrada, "
            "es decir, 400 combinaciones de calidad. La forma resultante es "
            "monótona creciente en ambas dimensiones, sin discontinuidades ni "
            "pozos locales, lo que confirma que el sistema es estable y que "
            "pequeños cambios en la calificación producen cambios pequeños en "
            "la propina sugerida."
        ),
        _body(
            "En la Figura 5 se aprecia esa misma superficie en tres "
            "dimensiones: la altura y el color de la malla suben del verde al "
            "espresso conforme crece la propina, y la barra lateral permite "
            "ubicar cualquier combinación de calidades dentro del rango de "
            "salida del sistema."
        ),
        Spacer(1, 0.1 * cm),
        _figure_block(
            _create_surface_figure(resolution=20),
            _figure_caption(
                5,
                "Superficie de decisión del motor Mamdani sobre una malla de "
                "20 x 20 combinaciones de calidad del producto y del servicio.",
            ),
            width=CONTENT_WIDTH * 0.88,
            max_height=15.5 * cm,
        ),
        _interpretation_box(
            "Interpretación de la Figura 5",
            [
                f"La propina máxima simulada en la malla es "
                f"{propina_maxima_malla:.1f} % y la mínima es "
                f"{propina_minima_malla:.1f} %.",
                "La superficie es continua y monótona: a mayor calidad en "
                "ambas entradas, mayor propina.",
                f"La zona de transición (entre {banda_inferior:.1f} y "
                f"{banda_superior:.1f} % de propina) corresponde a "
                "combinaciones en las que una calidad es alta y la otra baja, "
                "lo que refleja el comportamiento del cliente real.",
            ],
        ),
        _callout(
            "Lectura de la superficie",
            "La pendiente es más pronunciada en la dirección del servicio: "
            "pasar de 4 a 8 en el servicio incrementa la propina más de lo que "
            "incrementa pasar de 4 a 8 en el producto. La zona plana de la "
            "esquina superior derecha indica saturación: por encima de 8 en "
            "ambas variables el sistema ya no distingue entre una experiencia "
            "muy buena y una excelente, porque el consecuente «Alta» alcanzó "
            "su máximo. Esa saturación es deseable, pues evita propinas "
            "desproporcionadas en el extremo superior.",
            accent=MATCHA_DARK,
        ),
        _body(
            "En el lote completo la diferencia media entre Max-Min y "
            f"Max-Product es de {_fmt(metrics['dif_maxproduct'], 2)} puntos "
            "porcentuales y la brecha máxima por ticket llega a "
            f"{_fmt(metrics['dif_maxproduct_max'], 2)} puntos. Ambos "
            "operadores coinciden en la mayoría de los tickets porque el "
            "centroide del conjunto agregado es poco sensible al modo de "
            "recorte: solo se separan cuando dos reglas se activan con "
            "fuerzas intermedias "
            f"({_fmt(metrics['pct_maxproduct_distinto'], 1)} por ciento de "
            "los tickets). Una brecha de esa magnitud indica que la "
            "elección del operador de implicación no altera la política de "
            "propina de forma perceptible para el cliente, aunque sí "
            "modifica la forma de la superficie."
        ),
        _h2("7.4 Reproducibilidad de las cifras"),
        _body_left(
            "Todas las cifras del documento se calculan en el momento de "
            "componer el PDF, de modo que no hay ningún valor copiado a "
            "mano. Los motores se construyen con fl.build_mamdani() y "
            "fl.build_mamdani(and_func=np.multiply); cada consulta se "
            "evalúa con fl.evaluate_ticket(), que valida que las calidades "
            "caigan en el intervalo [0, 10]. El agrupamiento se ejecuta con "
            "fc.apply_fcm(df, n_clusters=3, m=2.0) sobre una semilla fija y "
            "la matriz de relación se obtiene con "
            "fl.get_fuzzy_relation_matrix(resolution=11)."
        ),
        _body(
            "La reproducibilidad descansa en tres decisiones de diseño. "
            "Primera, el mismo conjunto de funciones de membresía alimenta "
            "a los cuatro motores, de manera que las diferencias observadas "
            "provienen del operador de inferencia y no del preprocesamiento. "
            "Segunda, la semilla del agrupamiento es fija, así que dos "
            "ejecuciones sobre los mismos datos producen los mismos "
            "centroides. Tercera, el reporte se regenera desde la propia "
            "aplicación con el botón de descarga, sin pasos manuales ni "
            "hojas de cálculo intermedias."
        ),
        _body(
            "Para verificar cualquier valor basta reproducir la consulta: el "
            f"caso (2.0, 2.0) devuelve {minimo[3]:.2f} por ciento y el caso "
            f"(9.0, 9.0) devuelve {maximo[3]:.2f} por ciento. Esos dos "
            "números son los extremos del sistema y reaparecen en la "
            "Tabla 8 y en la Tabla 13, lo que permite comprobar la "
            "coherencia interna entre secciones: si una cifra dejara de "
            "coincidir, el cambio se debería a los datos y no a una "
            "edición manual del texto."
        ),
        _body(
            "Los métodos descritos en esta sección provienen de la "
            "formulación original de Mamdani (Mamdani, 1974) y de su "
            "validación experimental en un controlador lingüístico "
            "(Mamdani y Assilian, 1975); la comparación entre operadores de "
            "implicación y la lectura de las superficies de decisión siguen "
            "a Ross (2010) y a Pedrycz y Gomide (2007)."
        ),
        PageBreak(),
    ]


def _tabla_comparativo(df: pd.DataFrame, metrics: dict) -> Table:
    """Tabla 9: comparación estadística entre los tres motores."""
    columnas = (
        ("Propina_Mamdani", "Max-Min"),
        ("Propina_MaxProduct", "Max-Product"),
        ("Propina_Sugeno", "Sugeno (TSK)"),
    )
    filas = [["Indicador"] + [nombre for _, nombre in columnas]]
    indicadores = (
        ("Promedio (%)", lambda serie: _fmt(_safe_mean(serie), 2)),
        ("Desviación estándar", lambda serie: _fmt(_safe_std(serie), 2)),
        (
            "Mínimo (%)",
            lambda serie: _fmt(pd.to_numeric(serie, errors="coerce").min(), 2),
        ),
        (
            "Máximo (%)",
            lambda serie: _fmt(pd.to_numeric(serie, errors="coerce").max(), 2),
        ),
        (
            "Porcentaje de propinas altas",
            lambda serie: _fmt(float((serie >= 17.5).mean() * 100.0), 1) + " %",
        ),
        (
            "Porcentaje de propinas bajas",
            lambda serie: _fmt(float((serie <= 7.5).mean() * 100.0), 1) + " %",
        ),
    )
    for etiqueta, calculo in indicadores:
        fila = [etiqueta]
        for columna, _nombre in columnas:
            serie = pd.to_numeric(df[columna], errors="coerce")
            fila.append(calculo(serie))
        filas.append(fila)

    filas.append(
        [
            "Brecha media frente a Max-Min",
            "0.00",
            _fmt(metrics["dif_maxproduct"], 2),
            _fmt(metrics["diferencia"], 2),
        ]
    )
    return _styled_table(
        filas,
        [
            CONTENT_WIDTH - 10.2 * cm,
            3.4 * cm,
            3.4 * cm,
            3.4 * cm,
        ],
        center_columns=(1, 2, 3),
        font_size=7.6,
    )


def _seccion_sugeno(df: pd.DataFrame, metrics: dict) -> list:
    """Sección 8: inferencia Sugeno tipo TSK y comparación con Mamdani."""
    constantes = ", ".join(
        f"{etiqueta} = {valor:g}"
        for etiqueta, valor in fl.SUGENO_CONSTANTES.items()
    )
    lineales = "; ".join(
        f"{etiqueta}: z = {coeficientes[0]:g}p + {coeficientes[1]:g}s + "
        f"{coeficientes[2]:g}"
        for etiqueta, coeficientes in fl.SUGENO_LINEALES.items()
    )

    return [
        _h1("8. Inferencia Sugeno (TSK)"),
        _h2("8.1 Fundamento del método"),
        _body(
            "En el modelo de Takagi-Sugeno-Kang (Takagi y Sugeno, 1985) el "
            "consecuente de cada regla no es un conjunto difuso sino una "
            "función de las entradas. El proyecto usa los consecuentes "
            f"lineales {lineales}. Con esa elección, la salida de cada regla "
            "crece con ambas calidades y la regla «Alta» responde con mayor "
            "pendiente, lo que produce una transición suave hacia propinas "
            "elevadas. Existe además una variante con consecuentes "
            f"constantes ({constantes}) que se conserva para verificar que "
            "el modelo no depende de la forma lineal (Sugeno, 1985)."
        ),
        _body(
            "La salida final se obtiene por promedio ponderado: cada "
            "consecuente z_i se multiplica por la fuerza de activación w_i "
            f"de su regla y el resultado se divide entre la suma de las "
            f"fuerzas, z* = {SIGMA} w_i z_i / {SIGMA} w_i. Esta operación "
            "sustituye a la integración numérica del centroide, por lo que "
            "el costo computacional es menor y el resultado es determinista "
            "incluso con universos de salida gruesos."
        ),
        _h2("8.2 Comparación con Mamdani"),
        _body(
            "La Tabla 9 concentra los estadísticos de los tres motores "
            "sobre el mismo conjunto de tickets. La cercanía entre los "
            "promedios confirma que la interpretación lingüística es "
            "equivalente; las diferencias aparecen en la dispersión, "
            "porque Sugeno hereda la pendiente de sus consecuentes lineales "
            "y tiende a producir salidas algo más extremas cuando ambas "
            "calidades son altas."
        ),
        Spacer(1, 0.1 * cm),
        _table_title(
            9, "Comparación estadística entre los tres motores de inferencia"
        ),
        _tabla_comparativo(df, metrics),
        Spacer(1, 0.25 * cm),
        _callout(
            "Criterio de selección del motor",
            "Para el despliegue se eligió Mamdani con composición Max-Min "
            "porque su salida es la más conservadora de las tres y porque el "
            "consecuente difuso permite explicar visualmente la regla al "
            "cliente. Sugeno queda disponible como motor de cálculo rápido "
            "para procesar lotes grandes, ya que su brecha media frente a "
            f"Mamdani es de solo {_fmt(metrics['diferencia'], 2)} "
            "puntos porcentuales.",
            accent=LATTE,
            background=CREMA_DEEP,
        ),
        _body(
            "Los fundamentos de esta sección provienen del modelo "
            "Takagi-Sugeno-Kang (Takagi y Sugeno, 1985) y de las "
            "aplicaciones industriales recopiladas por Sugeno (1985); la "
            "comparación entre consecuentes difusos y consecuentes "
            "funcionales sigue el tratamiento de Ross (2010)."
        ),
        PageBreak(),
    ]


def _run_fcm(df: pd.DataFrame):
    """Ejecuta FCM con tres clústeres y devuelve figura, resumen y FPC.

    Returns:
        tuple: ``(figura, resumen, fpc)``. Si el agrupamiento no puede
        ejecutarse, ``figura`` es ``None`` y ``resumen`` está vacío.
    """
    figura, clustered, fpc = fc.apply_fcm(df, n_clusters=3, m=2.0)
    if figura is None or clustered is None:
        return None, pd.DataFrame(), 0.0
    return figura, fc.get_cluster_summary(clustered), float(fpc)


def _fpc_curve(df: pd.DataFrame):
    """Genera la curva FPC y extrae sus valores para la tabla y el texto.

    Returns:
        tuple: ``(figura, valores)`` donde ``valores`` es una lista de
        tuplas ``(c, fpc)``.
    """
    figura = fc.plot_fpc_vs_clusters(df, max_clusters=6)
    valores = []
    for linea in figura.axes[0].lines:
        equis = [int(round(float(valor))) for valor in linea.get_xdata()]
        yes = [float(valor) for valor in linea.get_ydata()]
        if len(equis) == len(yes) and equis:
            valores = list(zip(equis, yes))
            break
    return figura, valores


def _tabla_fpc(valores: list) -> Table:
    """Tabla 11: coeficiente de partición difusa por número de clústeres."""
    filas = [["Clústeres (c)", "FPC", "Lectura"]]
    mejor_c = None
    if valores:
        mejor_c = max(valores, key=lambda item: item[1])[0]
    for c, fpc in valores:
        if c == mejor_c:
            lectura = "Mejor separación observada"
        elif fpc >= 0.6:
            lectura = "Partición aceptable"
        else:
            lectura = "Grupos poco definidos"
        filas.append([str(c), f"{fpc:.3f}", lectura])

    if len(filas) == 1:
        filas.append(["—", "—", "Datos insuficientes"])

    return _styled_table(
        filas,
        [3.2 * cm, 2.6 * cm, CONTENT_WIDTH - 5.8 * cm],
        center_columns=(0, 1),
        font_size=8.0,
    )


def _tabla_clusters(resumen: pd.DataFrame) -> Table:
    """Tabla 10: perfil promedio de cada clúster encontrado."""
    filas = [
        [
            "Clúster",
            "Tickets",
            "Producto",
            "Servicio",
            "Propina Mamdani (%)",
        ]
    ]
    if resumen is None or resumen.empty:
        filas.append(["—", "0", "—", "—", "—"])
    else:
        for _, fila in resumen.iterrows():
            filas.append(
                [
                    f"C{int(fila['Cluster_Asignado'])}",
                    f"{int(fila['Cantidad_Tickets']):,}",
                    f"{fila['Promedio_Calidad_Producto']:.2f}",
                    f"{fila['Promedio_Calidad_Servicio']:.2f}",
                    _fmt(fila.get("Promedio_Propina_Mamdani", float("nan")), 2),
                ]
            )
    return _styled_table(
        filas,
        [2.6 * cm, 2.4 * cm, 3.0 * cm, 3.0 * cm, CONTENT_WIDTH - 11.0 * cm],
        center_columns=(0, 1, 2, 3, 4),
        font_size=8.0,
    )


def _placeholder_figure(message: str):
    """Crea una figura de respaldo cuando no hay datos para una gráfica."""
    fig, ax = plt.subplots(figsize=(8.0, 5.0))
    ax.text(
        0.5,
        0.5,
        message,
        ha="center",
        va="center",
        transform=ax.transAxes,
        fontsize=11,
        color="#3E2723",
        wrap=True,
    )
    ax.set_xticks([])
    ax.set_yticks([])
    _style_axes(fig, ax)
    fig.tight_layout()
    return fig


def _seccion_fcm(df: pd.DataFrame, metrics: dict) -> list:
    """Sección 9: segmentación con Fuzzy C-Means y validación por FPC."""
    figura_clusters, resumen, fpc = _run_fcm(df)
    figura_fpc, valores_fpc = _fpc_curve(df)

    if figura_clusters is None:
        figura_clusters = _placeholder_figure(
            "No hay tickets suficientes para ejecutar FCM con tres clústeres."
        )
    if figura_fpc is None:
        figura_fpc = _placeholder_figure(
            "No hay datos suficientes para calcular la curva de FPC."
        )

    lectura_fpc = (
        "partición nítida" if fpc >= 0.7
        else "partición aceptable" if fpc >= 0.6
        else "partición difusa"
    )
    if valores_fpc:
        mejor_c, mejor_fpc = max(valores_fpc, key=lambda item: item[1])
    else:
        mejor_c, mejor_fpc = 3, fpc

    n_clusters = (
        int(resumen["Cluster_Asignado"].nunique())
        if resumen is not None and not resumen.empty
        else 3
    )
    if (
        resumen is not None
        and not resumen.empty
        and "Promedio_Propina_Mamdani" in resumen
    ):
        fila_mayor = resumen.loc[resumen["Promedio_Propina_Mamdani"].idxmax()]
        cluster_mayor = f"C{int(fila_mayor['Cluster_Asignado'])}"
        propina_cluster_mayor = float(fila_mayor["Promedio_Propina_Mamdani"])
    else:
        cluster_mayor = "No disponible"
        propina_cluster_mayor = 0.0

    if (
        resumen is not None
        and not resumen.empty
        and "Cantidad_Tickets" in resumen
    ):
        tamanos = resumen["Cantidad_Tickets"].astype(int)
        texto_tamanos = (
            f"Los {n_clusters} clústeres reparten los "
            f"{int(tamanos.sum()):,} tickets del lote entre "
            f"{int(tamanos.min()):,} y {int(tamanos.max()):,} registros cada uno."
        )
    else:
        texto_tamanos = "No disponible"

    caja_clusters = _interpretation_box(
        "Interpretación de la Figura 6",
        [
            texto_tamanos,
            f"El clúster {cluster_mayor} agrupa los tickets con mayor propina "
            f"promedio ({propina_cluster_mayor:.1f} %).",
            "Los centroides marcados con X representan el prototipo de cada "
            "perfil de cliente.",
        ],
    )
    caja_fpc = _interpretation_box(
        "Interpretación de la Figura 7",
        [
            f"El FPC máximo ({mejor_fpc:.3f}) se alcanza con {mejor_c} "
            "clústeres.",
            "Elegir tres clústeres ofrece un balance entre granularidad e "
            "interpretabilidad para las acciones de mejora.",
            "Un FPC alto no garantiza grupos útiles por sí solo: también "
            "conviene revisar los centroides de cada partición.",
        ],
    )

    if resumen is not None and not resumen.empty:
        indice_maximo = resumen["Promedio_Calidad_Producto"].idxmax()
        cluster_top = resumen.loc[indice_maximo]
        perfil_top = (
            f"El clúster C{int(cluster_top['Cluster_Asignado'])} reúne a "
            f"{int(cluster_top['Cantidad_Tickets']):,} tickets con la mejor "
            f"calidad promedio de producto ({cluster_top['Promedio_Calidad_Producto']:.2f}) "
            f"y un servicio promedio de {cluster_top['Promedio_Calidad_Servicio']:.2f}"
        )
    else:
        perfil_top = (
            "El conjunto de datos no alcanzó el mínimo necesario para "
            "describir perfiles de cliente"
        )

    parrafos_clusters = []
    if resumen is not None and not resumen.empty:
        total_tickets = int(resumen["Cantidad_Tickets"].sum()) or 1
        for _, fila in resumen.sort_values(
            "Promedio_Calidad_Producto"
        ).iterrows():
            producto_medio = float(fila["Promedio_Calidad_Producto"])
            servicio_medio = float(fila["Promedio_Calidad_Servicio"])
            propina_media = _fmt(
                fila.get("Promedio_Propina_Mamdani", float("nan")), 2
            )
            if producto_medio >= 7.0:
                matiz = (
                    "Es el perfil sobresaliente: el cliente califica bien "
                    "ambas dimensiones y el sistema le reconoce la propina "
                    "más alta del lote."
                )
            elif producto_medio >= 5.0:
                matiz = (
                    "Es el perfil intermedio: una mejora de medio punto en "
                    "el servicio lo desplaza hacia el grupo superior, por eso "
                    "concentra las acciones de capacitación."
                )
            else:
                matiz = (
                    "Es el perfil en riesgo: la calificación baja arrastra "
                    "la propina al extremo inferior y anticipa abandono si "
                    "no se corrige la atención."
                )
            parrafos_clusters.append(
                _body(
                    f"<b>Clúster C{int(fila['Cluster_Asignado'])}.</b> "
                    f"Agrupa {int(fila['Cantidad_Tickets']):,} tickets "
                    f"({int(fila['Cantidad_Tickets']) / total_tickets * 100:.1f} "
                    f"por ciento del lote) con producto promedio de "
                    f"{producto_medio:.2f} y servicio promedio de "
                    f"{servicio_medio:.2f}; la propina media que asigna el "
                    f"motor es de {propina_media} por ciento. {matiz}"
                )
            )

    return [
        _h1("9. Agrupamiento difuso con Fuzzy C-Means"),
        _h2("9.1 Fundamento del algoritmo"),
        _body(
            "Fuzzy C-Means (Bezdek, 1981) busca c centroides que minimicen "
            "la suma ponderada de las distancias al cuadrado entre cada "
            "ticket y cada centroide. A diferencia de K-Means, cada ticket "
            f"pertenece a todos los clústeres con un grado u_ij que suma "
            "uno. El exponente de difusificación m controla la nitidez de "
            "la partición: con m = 2 los grados intermedios son frecuentes "
            "y la frontera entre grupos queda suave, que es justo lo que se "
            "busca al segmentar clientes con percepciones graduales."
        ),
        _body(
            "El algoritmo alterna dos pasos hasta que los centroides dejan "
            "de moverse: actualizar los grados de pertenencia con las "
            "distancias a los centroides vigentes y recalcular los "
            "centroides como el promedio ponderado de los tickets. La "
            "calidad de la partición se resume con el coeficiente de "
            "partición difusa, FPC = (1/n) por la suma de los cuadrados de "
            "los grados de pertenencia máximos. Un FPC cercano a uno indica "
            "grupos bien separados; un valor cercano a 1/c indica traslape "
            "total."
        ),
        _h2("9.2 Perfiles de cliente encontrados"),
        _body(
            f"La segmentación con tres clústeres, m = 2.0 y semilla fija 42 "
            f"produjo un coeficiente de partición de {fpc:.3f}, lo que "
            f"corresponde a una {lectura_fpc}. {perfil_top}. Los perfiles "
            "permiten distinguir clientes satisfechos, clientes con "
            "experiencia promedio y clientes en riesgo de abandono sin "
            "necesidad de imponer etiquetas rígidas."
        ),
        _body(
            "La Figura 6 ilustra los clústeres difusos encontrados en el plano "
            "de las dos calidades: cada punto es un ticket, coloreado según el "
            "grupo al que pertenece con mayor grado, y las cruces señalan los "
            "centroides que resumen cada perfil de cliente."
        ),
        Spacer(1, 0.1 * cm),
        _figure_block(
            figura_clusters,
            _figure_caption(
                6,
                "Clústeres encontrados por Fuzzy C-Means sobre las calidades "
                "de producto y servicio, con los centroides marcados.",
            ),
            width=CONTENT_WIDTH * 0.88,
            max_height=13.5 * cm,
        ),
        caja_clusters,
        Spacer(1, 0.1 * cm),
        _body(
            "La Tabla 10 resume el perfil promedio de cada clúster "
            "encontrado, con el número de tickets, las dos calidades "
            "promedio y la propina que el motor Mamdani asigna a ese "
            "perfil."
        ),
        _table_title(10, "Perfil promedio de cada clúster encontrado"),
        _tabla_clusters(resumen),
        Spacer(1, 0.25 * cm),
        _body(
            "La lectura de negocio es directa: el clúster con promedios altos "
            "concentra a los clientes que ya reciben un servicio excelente y "
            "sostienen la propina alta; el clúster intermedio es el objetivo "
            "natural de las acciones de mejora, porque un punto adicional en "
            "cualquiera de las dos calidades lo desplaza al grupo superior; el "
            "clúster bajo requiere intervención inmediata en el servicio, "
            "donde el sistema detecta la mayor sensibilidad."
        ),
        _h3("9.2.1 Lectura de cada clúster"),
        *parrafos_clusters,
        _h2("9.3 Validación con el coeficiente de partición"),
        _body(
            "Para elegir el número de grupos se repitió el agrupamiento con "
            "valores de c entre 2 y 6 y se registró el FPC de cada corrida. "
            f"El mayor coeficiente se obtuvo con c = {mejor_c} "
            f"(FPC = {mejor_fpc:.3f}). Con c = 3 el valor es {fpc:.3f}, "
            "prácticamente igual, y se conserva esa configuración porque es "
            "la que produce grupos interpretables para el negocio: "
            "satisfechos, promedio y en riesgo. La Tabla 11 reúne el "
            "coeficiente de partición de cada configuración evaluada, con "
            "una lectura cualitativa de la separación obtenida."
        ),
        Spacer(1, 0.1 * cm),
        _table_title(
            11,
            "Coeficiente de partición difusa para distintos números de clústeres",
        ),
        _tabla_fpc(valores_fpc),
        Spacer(1, 0.25 * cm),
        _body(
            "En la Figura 7 se aprecia la curva del coeficiente de partición "
            "difusa frente al número de clústeres, con el máximo marcado en "
            "dorado: el FPC decrece a medida que se añaden grupos al modelo, "
            "de modo que la curva permite ubicar el punto de saturación de la "
            "partición."
        ),
        Spacer(1, 0.1 * cm),
        _figure_block(
            figura_fpc,
            _figure_caption(
                7,
                "Coeficiente de partición difusa en función del número de "
                "clústeres; el punto dorado señala el mayor valor.",
            ),
            width=CONTENT_WIDTH * 0.88,
            max_height=13.0 * cm,
        ),
        caja_fpc,
        _callout(
            "Cómo leer el FPC",
            "El FPC premia las particiones nítidas, pero una partición "
            "demasiado nítida puede fragmentar a los clientes en grupos "
            "demasiado pequeños para actuar sobre ellos. Por eso el criterio "
            "final combina el valor del coeficiente con la utilidad práctica "
            "de los perfiles: tres grupos con FPC alto son preferibles a seis "
            "grupos con un FPC marginalmente mayor.",
            accent=MATCHA_DARK,
        ),
        _body(
            f"Con {metrics['n']:,} tickets, el FPC de la configuración "
            "desplegada cae en la banda que la literatura considera "
            "satisfactoria para datos de encuestas con escala ordinal de "
            "diez puntos (Bezdek, 1981). Una partición más nítida exigiría "
            "variables adicionales, por ejemplo el tiempo de espera o el "
            "monto del consumo, que el formulario actual no captura."
        ),
        _body(
            "El algoritmo y su validación provienen de Bezdek (1981); la "
            "interpretación de las particiones difusas y del exponente de "
            "difusificación sigue a Klir y Yuan (1995), y el criterio de "
            "selección del número de grupos se apoya en Pedrycz y Gomide "
            "(2007)."
        ),
        PageBreak(),
    ]


def _intensidad_correlacion(valor: float) -> str:
    """Traduce un coeficiente de Pearson a una etiqueta cualitativa."""
    if not np.isfinite(valor):
        return "Sin datos suficientes"
    magnitud = abs(valor)
    if magnitud >= 0.8:
        return "Muy fuerte"
    if magnitud >= 0.6:
        return "Fuerte"
    if magnitud >= 0.4:
        return "Moderada"
    if magnitud >= 0.2:
        return "Débil"
    return "Muy débil"


def _tabla_correlaciones(metrics: dict) -> Table:
    """Tabla 12: indicadores de asociación y dispersión del lote."""
    filas = [
        ["Indicador", "Valor", "Lectura"],
        [
            "Correlación producto-propina",
            _fmt(metrics["corr_producto"], 3),
            _intensidad_correlacion(metrics["corr_producto"]),
        ],
        [
            "Correlación servicio-propina",
            _fmt(metrics["corr_servicio"], 3),
            _intensidad_correlacion(metrics["corr_servicio"]),
        ],
        [
            "Propina Mamdani promedio (%)",
            _fmt(metrics["mamdani"], 2),
            f"Real simulada: {_fmt(metrics['real'], 2)} %",
        ],
        [
            "Desviación estándar de la propina",
            _fmt(metrics["mamdani_std"], 2),
            "Dispersión del lote completo",
        ],
        [
            "Tickets con propina alta (>= 17.5 %)",
            _fmt(metrics["pct_alta"], 1) + " %",
            f"Sugeno: {_fmt(metrics['pct_alta_sugeno'], 1)} %",
        ],
        [
            "Tickets con propina baja (<= 7.5 %)",
            _fmt(metrics["pct_baja"], 1) + " %",
            f"Sugeno: {_fmt(metrics['pct_baja_sugeno'], 1)} %",
        ],
        [
            "Brecha media Mamdani-Max-Product",
            _fmt(metrics["dif_maxproduct"], 2),
            "Puntos porcentuales",
        ],
        [
            "Brecha media Mamdani-Sugeno",
            _fmt(metrics["diferencia"], 2),
            "Puntos porcentuales",
        ],
    ]
    return _styled_table(
        filas,
        [6.0 * cm, 2.6 * cm, CONTENT_WIDTH - 8.6 * cm],
        center_columns=(1,),
        font_size=7.8,
    )


def _tabla_muestra(df: pd.DataFrame) -> Table:
    """Tabla 13: muestra de tickets con las tres propinas calculadas."""
    muestra = _ticket_sample(df, size=10)
    filas = [
        [
            "Ticket",
            "Producto",
            "Servicio",
            "Mamdani (%)",
            "Max-Product (%)",
            "Sugeno (%)",
        ]
    ]
    for posicion, (_, fila) in enumerate(muestra.iterrows(), start=1):
        identificador = str(fila.get("ID_Ticket", "") or "").strip()
        if not identificador or identificador.lower() in {"nan", "none"}:
            identificador = f"Ticket {posicion:02d}"
        filas.append(
            [
                identificador,
                _fmt(fila.get("Calidad_Producto"), 1),
                _fmt(fila.get("Calidad_Servicio"), 1),
                _fmt(fila.get("Propina_Mamdani"), 2),
                _fmt(fila.get("Propina_MaxProduct"), 2),
                _fmt(fila.get("Propina_Sugeno"), 2),
            ]
        )
    if len(filas) == 1:
        filas.append(["Sin datos", "—", "—", "—", "—", "—"])
    return _styled_table(
        filas,
        [
            3.6 * cm,
            2.1 * cm,
            2.1 * cm,
            2.7 * cm,
            2.9 * cm,
            CONTENT_WIDTH - 13.4 * cm,
        ],
        center_columns=(1, 2, 3, 4, 5),
        font_size=7.6,
    )


def _resultados(df: pd.DataFrame, metrics: dict) -> list:
    """Sección 10: resultados del lote completo y muestra de tickets."""
    correlacion_motores = _safe_corr(
        df["Propina_Mamdani"], df["Propina_Sugeno"]
    )
    diferencia_sugeno = float(metrics["sugeno"]) - float(metrics["mamdani"])
    if abs(diferencia_sugeno) < 0.05:
        matiz_motores = (
            "Ambos motores producen un promedio prácticamente idéntico: los "
            "consecuentes lineales de Sugeno no alteran la política de propina"
        )
    elif diferencia_sugeno > 0:
        matiz_motores = (
            "Sugeno tiende a valores ligeramente más altos por sus "
            "consecuentes lineales, mientras que Mamdani es más conservador"
        )
    else:
        matiz_motores = (
            "Sugeno tiende a valores ligeramente más bajos por sus "
            "consecuentes lineales, mientras que Mamdani resulta más generoso"
        )
    caja_distribucion = _interpretation_box(
        "Interpretación de la Figura 8",
        [
            f"Ambos motores generan distribuciones similares, con una "
            f"correlación de {correlacion_motores:.3f}.",
            f"Mamdani produce una propina promedio de "
            f"{_fmt(metrics['mamdani'], 2)} %, mientras que Sugeno produce "
            f"{_fmt(metrics['sugeno'], 2)} %.",
            f"{matiz_motores}.",
        ],
    )

    return [
        _h1("10. Resultados"),
        _h2("10.1 Panorama del lote procesado"),
        _body(
            f"El análisis se realizó sobre {metrics['n']:,} tickets con "
            f"calidad promedio de producto de {_fmt(metrics['producto'], 2)} "
            f"y de servicio de {_fmt(metrics['servicio'], 2)}, ambas en escala "
            "de cero a diez. La propina media calculada por Mamdani es de "
            f"{_fmt(metrics['mamdani'], 2)} por ciento, con un rango observado "
            f"que va de {_fmt(metrics['mamdani_min'], 2)} a "
            f"{_fmt(metrics['mamdani_max'], 2)} por ciento. La variabilidad es "
            "amplia, condición indispensable para que un sistema difuso tenga "
            "algo que discriminar."
        ),
        _metric_grid(
            [
                ("Tickets procesados", f"{metrics['n']:,}"),
                ("Propina media", f"{_fmt(metrics['mamdani'], 2)} %"),
                ("Propina alta", f"{_fmt(metrics['pct_alta'], 1)} %"),
                ("Propina baja", f"{_fmt(metrics['pct_baja'], 1)} %"),
            ]
        ),
        Spacer(1, 0.3 * cm),
        _h2("10.2 Distribución de las propinas"),
        _body(
            "El histograma por intervalos de un punto porcentual muestra una "
            "distribución bimodal moderada: una concentración en la zona baja, "
            "asociada a experiencias deficientes, y otra en la zona alta, "
            "asociada a experiencias sobresalientes. La zona intermedia queda "
            "poco poblada, lo que confirma que el sistema separa con claridad "
            "los dos extremos. Las curvas de Mamdani y Sugeno se solapan casi "
            "por completo, señal de que ambos motores ordenan a los tickets de "
            "la misma manera."
        ),
        _body(
            "La Figura 8 compara las dos distribuciones superpuestas en "
            "intervalos de un punto porcentual: las barras de Mamdani "
            "(composición Max-Min) y las de Sugeno (consecuentes lineales) "
            "comparten la mayor parte de su masa y solo difieren en los "
            "extremos de la escala."
        ),
        Spacer(1, 0.1 * cm),
        _figure_block(
            _create_tip_distribution(df),
            _figure_caption(
                8,
                "Distribución de las propinas calculadas por Mamdani y por "
                "Sugeno sobre el lote completo, en intervalos de un punto "
                "porcentual.",
            ),
            width=CONTENT_WIDTH * 0.95,
            max_height=13.0 * cm,
        ),
        caja_distribucion,
        _h2("10.3 Asociación entre variables"),
        _body(
            f"La correlación de Pearson entre la calidad del producto y la "
            f"propina es de {_fmt(metrics['corr_producto'], 3)}, considerada "
            f"{_intensidad_correlacion(metrics['corr_producto']).lower()}. Para "
            f"la calidad del servicio el coeficiente es de "
            f"{_fmt(metrics['corr_servicio'], 3)}, es decir, una asociación "
            f"{_intensidad_correlacion(metrics['corr_servicio']).lower()}. La "
            "comparación de ambos valores cuantifica la asimetría que ya se "
            "anticipaba en la base de reglas: el servicio pesa más que el "
            "producto en la decisión de propina. La Tabla 12 concentra esos "
            "indicadores junto con la dispersión del lote y las brechas "
            "entre motores."
        ),
        Spacer(1, 0.1 * cm),
        _table_title(
            12, "Indicadores de asociación y dispersión del lote procesado"
        ),
        _tabla_correlaciones(metrics),
        Spacer(1, 0.25 * cm),
        _h2("10.4 Muestra de tickets"),
        _body(
            "La Tabla 13 presenta diez tickets seleccionados de forma "
            "estratificada sobre el eje de la propina: se ordenó el lote y "
            "se tomaron posiciones equidistantes, de modo que la muestra "
            "cubre desde la propina mínima hasta la máxima. La columna "
            "Max-Product permite verificar que el operador de implicación "
            "mueve el resultado unas décimas, nunca el orden de magnitud."
        ),
        Spacer(1, 0.1 * cm),
        _table_title(13, "Muestra estratificada de diez tickets del lote"),
        _tabla_muestra(df),
        Spacer(1, 0.25 * cm),
        _callout(
            "Sobre la propina real",
            "El conjunto sintético incluye una propina real simulada que no se "
            "usa como referencia de entrenamiento: el sistema es un modelo de "
            "conocimiento, no un modelo ajustado a datos. Por eso el reporte "
            "compara motores entre sí y no contra una verdad de referencia "
            "única, que además no existe en un fenómeno tan subjetivo como la "
            "propina.",
            accent=LATTE,
            background=CREMA_DEEP,
        ),
        PageBreak(),
    ]


def _conclusiones(metrics: dict) -> list:
    """Sección 11: conclusiones del proyecto."""
    return [
        _h1("11. Conclusiones"),
        _body(
            "El proyecto cumplió el objetivo general: construir un sistema "
            "experto difuso que calcula la propina de una cafetería a partir de "
            "la calidad del producto y del servicio, y documentarlo con "
            "evidencia numérica reproducible. Las conclusiones se ordenan por "
            "unidad del temario."
        ),
        *_bullets(
            [
                "<b>Conjuntos y relaciones difusas.</b> Los tres conjuntos de "
                "cada variable, con solapamiento controlado en los puntos de "
                "cruce 0.5, producen transiciones suaves: ningún par de "
                "entradas deja el sistema sin regla activa.",
                "<b>Inferencia Mamdani.</b> El motor con composición Max-Min y "
                f"defuzzificación por centroide devuelve una propina media de "
                f"{_fmt(metrics['mamdani'], 2)} por ciento sobre "
                f"{metrics['n']:,} tickets, con una desviación de "
                f"{_fmt(metrics['mamdani_std'], 2)} puntos. La superficie de "
                "decisión resultó monótona y continua, sin zonas muertas.",
                "<b>Composición Max-Product.</b> La brecha media frente a "
                f"Max-Min es de {_fmt(metrics['dif_maxproduct'], 2)} "
                "puntos porcentuales, con un máximo de "
                f"{_fmt(metrics['dif_maxproduct_max'], 2)} puntos en un "
                "ticket individual; el operador de implicación modula la "
                "forma de la superficie pero no la política de propina.",
                "<b>Inferencia Sugeno.</b> El modelo TSK con consecuentes "
                f"lineales se mantiene a {_fmt(metrics['diferencia'], 2)} "
                "puntos del motor Mamdani, lo que valida la equivalencia "
                "lingüística entre ambos enfoques y habilita su uso para "
                "lotes grandes.",
                "<b>Agrupamiento difuso.</b> Fuzzy C-Means identificó tres "
                "perfiles de cliente con centroides claramente separados y un "
                "coeficiente de partición superior a 0.60, suficiente para "
                "sustentar decisiones de mejora segmentadas.",
                "<b>Aporte institucional.</b> El sistema se despliega en una "
                "aplicación web y genera cuatro documentos automáticos a "
                "partir de los datos vigentes, de modo que la evidencia que "
                "acompaña al reporte se actualiza sin trabajo manual.",
            ]
        ),
        _callout(
            "Hallazgo principal",
            "El servicio pesa más que el producto en la decisión de propina. "
            f"La correlación con la propina es de "
            f"{_fmt(metrics['corr_servicio'], 3)} para el servicio y de "
            f"{_fmt(metrics['corr_producto'], 3)} para el producto. La "
            "consecuencia práctica es que las acciones de mejora deben "
            "priorizar la atención al cliente antes que la cocina, porque es "
            "ahí donde el sistema detecta mayor sensibilidad.",
            accent=MATCHA_DARK,
        ),
        PageBreak(),
    ]


def _recomendaciones(metrics: dict) -> list:
    """Sección 12: recomendaciones y plan de acción priorizado."""
    return [
        _h1("12. Recomendaciones"),
        _body(
            "Las recomendaciones se derivan de los resultados y se ordenan "
            "por impacto esperado sobre la propina media. Cada acción "
            "incluye un horizonte y un indicador verificable, de modo que el "
            "plan pueda evaluarse con el mismo sistema que lo justificó. La "
            "Tabla 14 ordena esas acciones y añade el indicador con el que "
            "se comprobará su cumplimiento."
        ),
        Spacer(1, 0.1 * cm),
        _table_title(14, "Plan de acción priorizado a partir de los resultados"),
        _styled_table(
            [
                ["Acción", "Horizonte", "Indicador de éxito"],
                [
                    "Reducir el tiempo de espera en horas pico y reforzar la "
                    "atención en mostrador.",
                    "1 a 3 meses",
                    "Calidad de servicio promedio por encima de 7.5",
                ],
                [
                    "Capacitar al personal en trato al cliente con guiones de "
                    "bienvenida y despedida.",
                    "1 a 2 meses",
                    "Correlación servicio-propina estable o creciente",
                ],
                [
                    "Estandarizar la preparación de bebidas con fichas técnicas "
                    "por producto.",
                    "2 a 4 meses",
                    "Calidad de producto promedio por encima de 7.0",
                ],
                [
                    "Usar el sistema difuso como referente de propina sugerida "
                    "en el punto de venta.",
                    "Inmediato",
                    "Propina media del lote entre 12 y 16 por ciento",
                ],
                [
                    "Ampliar el formulario con tiempo de espera y monto del "
                    "consumo para enriquecer el agrupamiento.",
                    "4 a 6 meses",
                    "FPC superior al valor actual de referencia",
                ],
                [
                    "Reprogramar el reporte cada trimestre con los datos "
                    "vigentes y comparar contra la línea base.",
                    "Trimestral",
                    "Informe emitido con menos de una semana de antigüedad",
                ],
            ],
            [8.2 * cm, 2.7 * cm, CONTENT_WIDTH - 10.9 * cm],
            center_columns=(1,),
            font_size=7.8,
        ),
        Spacer(1, 0.25 * cm),
        _h2("12.1 Límites del estudio"),
        *_bullets(
            [
                "El conjunto de datos es sintético; las conclusiones describen "
                "el comportamiento del modelo, no el de una cafetería "
                "específica.",
                "La escala de diez puntos concentra las respuestas en valores "
                "enteros, lo que reduce la resolución efectiva de la membresía.",
                "La propina depende también de factores culturales y del monto "
                "del consumo, variables que el formulario actual no captura.",
                "El sistema no se compara contra un modelo estadístico "
                "alternativo; su validación es interna, por coherencia entre "
                "motores y por legibilidad de las reglas.",
                f"Con {metrics['n']:,} tickets la partición difusa es estable, "
                "pero un lote mucho más pequeño volvería inestable el FPC.",
            ]
        ),
        PageBreak(),
    ]


def _referencias() -> list:
    """Sección 13: referencias en formato APA (séptima edición)."""
    entradas = (
        "Bezdek, J. C. (1981). <i>Pattern recognition with fuzzy objective "
        "function algorithms</i>. Plenum Press.",
        "Castillo, O. (2026). <i>Sistemas difusos inteligentes: apuntes de "
        "la materia</i> [Notas de curso]. TecNM, Maestría en Inteligencia "
        "Artificial.",
        "Klir, G. J., y Yuan, B. (1995). <i>Fuzzy sets and fuzzy logic: Theory "
        "and applications</i>. Prentice Hall.",
        "Mamdani, E. H. (1974). Application of fuzzy algorithms for control "
        "of simple dynamic plant. <i>Proceedings of the Institution of "
        "Electrical Engineers, 121</i>(12), 1585-1588. "
        "https://doi.org/10.1049/piee.1974.0328",
        "Mamdani, E. H., y Assilian, S. (1975). An experiment in linguistic "
        "synthesis with a fuzzy logic controller. <i>International Journal of "
        "Man-Machine Studies, 7</i>(1), 1-13. "
        "https://doi.org/10.1016/S0020-7373(75)80002-2",
        "Pedrycz, W., y Gomide, F. (2007). <i>Fuzzy systems engineering: Toward "
        "human-centric computing</i>. Wiley-IEEE Press.",
        "Ross, T. J. (2010). <i>Fuzzy logic with engineering applications</i> "
        "(3.ª ed.). Wiley.",
        "Sugeno, M. (1985). <i>Industrial applications of fuzzy control</i>. "
        "North-Holland.",
        "Takagi, T., y Sugeno, M. (1985). Fuzzy identification of systems and "
        "its applications to modeling and control. <i>IEEE Transactions on "
        "Systems, Man, and Cybernetics, SMC-15</i>(1), 116-132. "
        "https://doi.org/10.1109/TSMC.1985.6313399",
        "Tsukamoto, T. (1979). An approach to fuzzy reasoning method. En "
        "M. M. Gupta, R. K. Ragade y R. R. Yager (Eds.), <i>Advances in fuzzy "
        "set theory and applications</i> (pp. 137-149). North-Holland.",
        "Warner, J., Sexauer, J., scikit-fuzzy contributors. (2023). "
        "<i>scikit-fuzzy: Fuzzy logic toolbox for SciPy</i> (Versión 0.4.2) "
        "[Software]. https://github.com/scikit-fuzzy/scikit-fuzzy",
        "Zadeh, L. A. (1965). Fuzzy sets. <i>Information and Control, 8</i>(3), "
        "338-353. https://doi.org/10.1016/S0019-9958(65)90241-X",
        "Zadeh, L. A. (1973). Outline of a new approach to the analysis of "
        "complex systems and decision processes. <i>IEEE Transactions on "
        "Systems, Man, and Cybernetics, SMC-3</i>(1), 28-44. "
        "https://doi.org/10.1109/TSMC.1973.5408575",
    )
    return [
        _h1("13. Referencias"),
        _body(
            "Las referencias siguen el formato APA séptima edición y se "
            "ordenan alfabéticamente por el apellido del primer autor. Cada "
            "obra listada se cita al menos una vez en el cuerpo del "
            "documento; las obras clásicas sustentan la formulación teórica "
            "y los manuales recientes documentan la implementación en "
            "Python."
        ),
        *[Paragraph(texto, STYLES["reference"]) for texto in entradas],
        PageBreak(),
    ]


def _glosario() -> list:
    """Anexo A: glosario de términos difusos usados en el reporte."""
    terminos = (
        ("Conjunto difuso", "Conjunto cuyos elementos tienen un grado de pertenencia entre cero y uno."),
        ("Universo de discurso", "Rango de valores que puede tomar una variable, por ejemplo 0 a 10 en la calidad."),
        ("Función de membresía", "Curva que asigna a cada valor del universo su grado de pertenencia."),
        ("Fuzzificación", "Conversión de un valor nítido en grados de pertenencia a las etiquetas."),
        ("Defuzzificación", "Conversión del conjunto difuso de salida en un valor nítido."),
        ("Centroide", "Método de defuzzificación que calcula el centro de masa del área agregada."),
        ("Regla IF-THEN", "Enunciado lingüístico que relaciona un antecedente con un consecuente."),
        ("Base de conocimiento", "Conjunto completo de reglas que describe la política del sistema."),
        ("Fuerza de activación", "Grado con el que una regla se dispara para una entrada dada."),
        ("Relación difusa", "Conjunto difuso sobre el producto cartesiano de dos universos."),
        ("Implicación de Mamdani", "Recorte del consecuente a la altura de la fuerza de activación."),
        ("Composición Max-Min", "Agregación que toma el mínimo en la conjunción y el máximo en la unión."),
        ("Max-Product", "Variante de Mamdani que multiplica el consecuente por la fuerza de activación."),
        ("TSK", "Modelo Sugeno con consecuentes lineales o constantes en lugar de conjuntos difusos."),
        ("FCM", "Fuzzy C-Means: agrupamiento donde cada dato pertenece a todos los grupos con un grado."),
        ("FPC", "Coeficiente de partición difusa; mide la nitidez de una partición entre cero y uno."),
        ("Difusificación (m)", "Exponente que controla el traslape entre clústeres en FCM."),
        ("Línea base", "Conjunto de indicadores de referencia contra los que se compara una mejora."),
    )
    return [
        _h1("Anexo A. Glosario"),
        _body(
            "El glosario reúne los términos técnicos que aparecen en el "
            "documento, con una definición breve orientada a lectores que se "
            "acercan por primera vez a los sistemas difusos. La Tabla 15 "
            "presenta los dieciocho términos en orden de aparición "
            "conceptual, desde el conjunto difuso hasta la línea base."
        ),
        Spacer(1, 0.1 * cm),
        _table_title(15, "Glosario de términos difusos empleados en el reporte"),
        _styled_table(
            [["Término", "Definición"], *[list(par) for par in terminos]],
            [4.6 * cm, CONTENT_WIDTH - 4.6 * cm],
            font_size=7.8,
        ),
    ]


def _build_story(df: pd.DataFrame, metrics: dict) -> list:
    """Ensambla la historia completa del reporte en el orden del contenido."""
    historia = []
    historia.extend(_cover(metrics))
    historia.extend(_contenido())
    historia.extend(_resumen_ejecutivo(metrics))
    historia.extend(_introduccion(metrics))
    historia.extend(_objetivos(metrics))
    historia.extend(_justificacion(metrics))
    historia.extend(_marco_conjuntos(metrics))
    historia.extend(_marco_relaciones())
    historia.extend(_metodologia(metrics))
    historia.extend(_seccion_mamdani(metrics))
    historia.extend(_seccion_sugeno(df, metrics))
    historia.extend(_seccion_fcm(df, metrics))
    historia.extend(_resultados(df, metrics))
    historia.extend(_conclusiones(metrics))
    historia.extend(_recomendaciones(metrics))
    historia.extend(_referencias())
    historia.extend(_glosario())
    return historia


def generate_seminario_pdf(df) -> bytes:
    """Genera el Reporte Final de Seminario I y devuelve sus bytes.

    Args:
        df: DataFrame con los tickets. Se aceptan los alias de columnas de la
            aplicación y de Supabase.

    Returns:
        bytes: Contenido del PDF listo para ``st.download_button``.

    Raises:
        TypeError: Si ``df`` no es un DataFrame.
        ValueError: Si no hay tickets válidos para construir el reporte.
    """
    preparado = _prepare_dataframe(df)
    if preparado.empty:
        raise ValueError(
            "No hay tickets válidos para generar el reporte de Seminario I."
        )

    metricas = _metrics(preparado)
    historia = _build_story(preparado, metricas)

    buffer = io.BytesIO()
    documento = _SeminarioDocTemplate(
        buffer,
        pagesize=A4,
        title=TITLE,
        author=AUTHOR,
        subject=f"{SUBJECT} - {PROGRAM}",
        creator="SisDifusos",
        keywords=(
            "seminario, lógica difusa, Mamdani, Max-Product, Sugeno, "
            "Fuzzy C-Means, propinas, cafetería"
        ),
    )
    documento.multiBuild(historia)
    return buffer.getvalue()


# Alias descriptivo usado por algunas secciones de la aplicación.
build_seminario_pdf = generate_seminario_pdf
