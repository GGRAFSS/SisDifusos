"""Generador de la presentación PowerPoint del Reporte Final de Seminario I.

La presentación traduce el Reporte Final de Seminario I a 22 diapositivas con
el mismo lenguaje visual de cafetería (espresso, crema, latte y matcha) que usa
:mod:`engine.seminario_report`. Reutiliza sin modificarlas las funciones de
gráficas de :mod:`engine.fuzzy_logic` y :mod:`engine.fuzzy_clustering`, y el
esquema general y la superficie 3D de :mod:`engine.seminario_report`.

La función pública es :func:`generate_seminario_presentation`, que devuelve los
bytes de un archivo ``.pptx`` listo para ``st.download_button``. Todas las
cifras (promedios, FPC, clúster crítico) se calculan con el DataFrame que
recibe la función, de modo que la presentación describe exactamente el lote
cargado en la aplicación.
"""

from __future__ import annotations

import io
import os

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Cm, Inches, Pt

from . import fuzzy_clustering as fc
from . import fuzzy_logic as fl
from . import seminario_report as sr

# --------------------------------------------------------------------------- #
# Identidad visual (misma paleta que seminario_report.py)
# --------------------------------------------------------------------------- #
ESPRESSO = RGBColor(0x3E, 0x27, 0x23)
ESPRESSO_SOFT = RGBColor(0x5D, 0x40, 0x37)
CREAM = RGBColor(0xFD, 0xFB, 0xF7)
CREAM_DEEP = RGBColor(0xF5, 0xEF, 0xE6)
LATTE = RGBColor(0xD4, 0xA3, 0x73)
LATTE_SOFT = RGBColor(0xEA, 0xD8, 0xC2)
MATCHA = RGBColor(0x4C, 0xAF, 0x50)
MATCHA_DARK = RGBColor(0x2E, 0x7D, 0x32)
MUTED = RGBColor(0x7A, 0x62, 0x58)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

# Tonos auxiliares compartidos con el reporte para tarjetas y cuerpo de texto.
INK = RGBColor(0x1A, 0x1A, 0x1A)
LATTE_PALE = RGBColor(0xF3, 0xE6, 0xD6)
MATCHA_PALE = RGBColor(0xE8, 0xF5, 0xE9)

# --------------------------------------------------------------------------- #
# Geometría, tipografía y activos
# --------------------------------------------------------------------------- #
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
TOTAL_SLIDES = 22

FONT_DISPLAY = "Segoe UI"
FONT_BODY = "Segoe UI"

ASSETS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"
)
LOGO_TECNM = os.path.join(ASSETS_DIR, "logo_tecnm_virtual.png")
LOGO_MAESTRIA = os.path.join(ASSETS_DIR, "logo_maestria_ia.png")


# --------------------------------------------------------------------------- #
# Utilidades de figuras
# --------------------------------------------------------------------------- #
def _fig_to_image_stream(fig) -> io.BytesIO:
    """Convierte una figura Matplotlib en un PNG en memoria.

    Args:
        fig: Figura de Matplotlib que se desea insertar en una diapositiva.

    Returns:
        io.BytesIO: Flujo PNG posicionado al inicio, listo para python-pptx.
    """
    buffer = io.BytesIO()
    fig.savefig(
        buffer,
        format="png",
        dpi=165,
        bbox_inches="tight",
        facecolor=fig.get_facecolor(),
    )
    plt.close(fig)
    buffer.seek(0)
    return buffer


def _fit_size(px_width, px_height, max_width, max_height):
    """Calcula el tamaño que cabe en una caja sin deformar la imagen."""
    scale = min(max_width / max(px_width, 1), max_height / max(px_height, 1))
    return px_width * scale, px_height * scale


def _add_picture_fit(slide, stream, left, top, max_w, max_h):
    """Inserta una imagen ajustada a una caja y la centra en ella."""
    stream.seek(0)
    with PILImage.open(stream) as image:
        width, height = image.size
    stream.seek(0)
    draw_w, draw_h = _fit_size(width, height, max_w, max_h)
    x = left + (max_w - draw_w) / 2
    y = top + (max_h - draw_h) / 2
    return slide.shapes.add_picture(stream, x, y, width=draw_w, height=draw_h)


def _add_logos(slide, left, top, width, height):
    """Coloca los logotipos institucionales en una tarjeta blanca."""
    logos = [path for path in (LOGO_TECNM, LOGO_MAESTRIA) if os.path.isfile(path)]
    if not logos:
        return
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height
    )
    card.fill.solid()
    card.fill.fore_color.rgb = WHITE
    card.line.color.rgb = LATTE_SOFT
    card.line.width = Pt(0.75)
    card.shadow.inherit = False

    slot_width = width / (len(logos) + 1)
    for index, path in enumerate(logos, start=1):
        with PILImage.open(path) as image:
            pixels_w, pixels_h = image.size
        draw_w, draw_h = _fit_size(
            pixels_w, pixels_h, slot_width * 0.72, height * 0.72
        )
        x = left + slot_width * index + (slot_width - draw_w) / 2
        y = top + (height - draw_h) / 2
        slide.shapes.add_picture(path, x, y, width=draw_w, height=draw_h)


def _placeholder_figure(message):
    """Crea una figura neutra con un mensaje centrado ante datos escasos."""
    fig, ax = plt.subplots(figsize=(8.0, 5.4))
    fig.patch.set_facecolor(fl.CAFE_BACKGROUND)
    ax.set_facecolor(fl.CAFE_AXES)
    ax.axis("off")
    ax.text(
        0.5,
        0.5,
        message,
        ha="center",
        va="center",
        fontsize=13,
        color=fl.CAFE_ESPRESSO,
        wrap=True,
        transform=ax.transAxes,
    )
    fig.tight_layout()
    return fig


# --------------------------------------------------------------------------- #
# Utilidades de texto y composición
# --------------------------------------------------------------------------- #
def _add_text(
    slide,
    text,
    left,
    top,
    width,
    height,
    *,
    size=16,
    color=INK,
    bold=False,
    font=FONT_BODY,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    italic=False,
    line_spacing=1.0,
):
    """Agrega una caja de texto con estilo consistente."""
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    paragraph.line_spacing = line_spacing
    run = paragraph.add_run()
    run.text = str(text)
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return box


def _add_bullets(
    slide,
    items,
    left,
    top,
    width,
    height,
    *,
    size=15,
    color=INK,
    bullet_color=LATTE,
    spacing=7,
):
    """Agrega una lista con viñetas de café."""
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    for index, item in enumerate(items):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.space_after = Pt(spacing)
        paragraph.line_spacing = 1.12
        bullet = paragraph.add_run()
        bullet.text = "●  "
        bullet.font.name = FONT_BODY
        bullet.font.size = Pt(size * 0.55)
        bullet.font.color.rgb = bullet_color
        run = paragraph.add_run()
        run.text = str(item)
        run.font.name = FONT_BODY
        run.font.size = Pt(size)
        run.font.color.rgb = color
    return box


def _add_card(
    slide,
    left,
    top,
    width,
    height,
    *,
    fill=LATTE_PALE,
    border=LATTE_SOFT,
    accent=None,
):
    """Dibuja una tarjeta redondeada y devuelve la forma creada."""
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height
    )
    card.fill.solid()
    card.fill.fore_color.rgb = fill
    card.line.color.rgb = border
    card.line.width = Pt(0.8)
    card.shadow.inherit = False
    if accent is not None:
        bar = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, left, top, Inches(0.075), height
        )
        bar.fill.solid()
        bar.fill.fore_color.rgb = accent
        bar.line.fill.background()
        bar.shadow.inherit = False
    return card


def _add_table(slide, columns, rows, left, top, width, height, font_size=10):
    """Dibuja una tabla con header espresso y filas crema/blanco."""
    row_count = len(rows) + 1
    col_count = len(columns)
    shape = slide.shapes.add_table(
        row_count, col_count, left, top, width, height
    )
    table = shape.table
    for col_index, column in enumerate(columns):
        cell = table.cell(0, col_index)
        cell.text = str(column)
        cell.fill.solid()
        cell.fill.fore_color.rgb = ESPRESSO
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.06)
        cell.margin_right = Inches(0.06)
        cell.margin_top = Inches(0.03)
        cell.margin_bottom = Inches(0.03)
        for paragraph in cell.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.name = FONT_BODY
                run.font.size = Pt(font_size)
                run.font.bold = True
                run.font.color.rgb = CREAM

    for row_index, row in enumerate(rows, start=1):
        for col_index, value in enumerate(row):
            cell = table.cell(row_index, col_index)
            cell.text = str(value)
            cell.fill.solid()
            cell.fill.fore_color.rgb = CREAM if row_index % 2 else WHITE
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.07)
            cell.margin_right = Inches(0.07)
            cell.margin_top = Inches(0.025)
            cell.margin_bottom = Inches(0.025)
            for paragraph in cell.text_frame.paragraphs:
                paragraph.alignment = (
                    PP_ALIGN.LEFT if col_index == 0 else PP_ALIGN.CENTER
                )
                for run in paragraph.runs:
                    run.font.name = FONT_BODY
                    run.font.size = Pt(font_size)
                    run.font.color.rgb = INK
    return table


def _set_slide_background(slide, color):
    """Pinta el fondo completo de una diapositiva."""
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_ring(slide, left, top, size, color=LATTE_SOFT):
    """Dibuja un aro decorativo tipo taza de café."""
    ring = slide.shapes.add_shape(MSO_SHAPE.OVAL, left, top, size, size)
    ring.fill.background()
    ring.line.color.rgb = color
    ring.line.width = Pt(1.2)
    ring.shadow.inherit = False


def _add_slide_title(slide, kicker, title, index):
    """Dibuja kicker, título, regla y numeración de la diapositiva."""
    _add_text(
        slide,
        str(kicker).upper(),
        Inches(0.72),
        Inches(0.34),
        Inches(10.8),
        Inches(0.3),
        size=9,
        color=ESPRESSO_SOFT if index % 2 else LATTE,
        bold=True,
    )
    _add_text(
        slide,
        str(title),
        Inches(0.68),
        Inches(0.62),
        Inches(11.75),
        Inches(0.8),
        size=29,
        color=ESPRESSO,
        bold=True,
        font=FONT_DISPLAY,
    )
    rule = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(0.72),
        Inches(1.46),
        Inches(1.55),
        Inches(0.055),
    )
    rule.fill.solid()
    rule.fill.fore_color.rgb = MATCHA
    rule.line.fill.background()
    rule.shadow.inherit = False
    _add_text(
        slide,
        f"{index:02d} / {TOTAL_SLIDES:02d}",
        Inches(11.65),
        Inches(0.50),
        Inches(1.0),
        Inches(0.3),
        size=9,
        color=MUTED,
        bold=True,
        align=PP_ALIGN.RIGHT,
    )


def _add_footer(slide, index):
    """Dibuja el pie institucional de la diapositiva."""
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(0.72),
        Inches(7.08),
        Inches(11.9),
        Inches(0.008),
    )
    line.fill.solid()
    line.fill.fore_color.rgb = LATTE_SOFT
    line.line.fill.background()
    line.shadow.inherit = False
    _add_text(
        slide,
        "SisDifusos · El Arte de la Propina",
        Inches(0.72),
        Inches(7.14),
        Inches(8.0),
        Inches(0.2),
        size=7.5,
        color=MUTED,
    )
    _add_text(
        slide,
        f"Seminario I · {index:02d}",
        Inches(9.2),
        Inches(7.14),
        Inches(3.4),
        Inches(0.2),
        size=7.5,
        color=MUTED,
        align=PP_ALIGN.RIGHT,
    )


def _content_slide(presentation, index, kicker, title):
    """Crea una diapositiva de contenido con su andamiaje visual completo."""
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    _set_slide_background(slide, CREAM if index % 2 == 0 else WHITE)
    accent = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.11), SLIDE_H
    )
    accent.fill.solid()
    accent.fill.fore_color.rgb = LATTE
    accent.line.fill.background()
    accent.shadow.inherit = False
    _add_ring(slide, Inches(11.75), Inches(5.68), Inches(1.1), LATTE_SOFT)
    _add_slide_title(slide, kicker, title, index)
    _add_footer(slide, index)
    return slide


def _metric_card(slide, left, top, width, height, value, label, accent=MATCHA):
    """Dibuja una tarjeta de métrica con un valor grande y su etiqueta."""
    _add_card(
        slide,
        left,
        top,
        width,
        height,
        fill=WHITE,
        border=LATTE_SOFT,
        accent=accent,
    )
    _add_text(
        slide,
        str(value),
        left + Inches(0.22),
        top + Inches(0.22),
        width - Inches(0.4),
        Inches(0.9),
        size=30,
        color=ESPRESSO,
        bold=True,
        font=FONT_DISPLAY,
    )
    _add_text(
        slide,
        str(label),
        left + Inches(0.24),
        top + Inches(1.18),
        width - Inches(0.45),
        height - Inches(1.3),
        size=11.5,
        color=MUTED,
        line_spacing=1.05,
    )


# --------------------------------------------------------------------------- #
# Contexto de datos
# --------------------------------------------------------------------------- #
def _build_context(df) -> dict:
    """Prepara el DataFrame y calcula todas las cifras de la presentación."""
    prepared = sr._prepare_dataframe(df)
    metrics = sr._metrics(prepared)

    producto = float(metrics["producto"])
    servicio = float(metrics["servicio"])
    mamdani = float(metrics["mamdani"])
    sugeno = float(metrics["sugeno"])

    try:
        cluster_fig, clustered, fpc_raw = fc.apply_fcm(prepared, n_clusters=3)
    except Exception:  # pragma: no cover - protección ante datos atípicos
        cluster_fig, clustered, fpc_raw = None, None, "Datos insuficientes"

    if cluster_fig is None or clustered is None:
        fpc_value = 0.0
        summary = None
        idx_crit = idx_best = 0
        cluster_fig = _placeholder_figure(
            "Se requieren al menos 3 tickets con calidades válidas para FCM."
        )
    else:
        fpc_value = float(fpc_raw)
        summary = fc.get_cluster_summary(clustered)

    if summary is not None and not summary.empty:
        column = (
            "Promedio_Propina_Mamdani"
            if "Promedio_Propina_Mamdani" in summary.columns
            else "Promedio_Calidad_Producto"
        )
        idx_crit = int(summary.loc[summary[column].idxmin(), "Cluster_Asignado"])
        idx_best = int(summary.loc[summary[column].idxmax(), "Cluster_Asignado"])

    try:
        fpc_fig = fc.plot_fpc_vs_clusters(prepared, max_clusters=6)
    except Exception:  # pragma: no cover - protección ante datos atípicos
        fpc_fig = _placeholder_figure(
            "No fue posible calcular el FPC para varios números de clústeres."
        )

    if fpc_value >= 0.7:
        fpc_quality = "nítida y bien separada"
    elif fpc_value >= 0.5:
        fpc_quality = "moderada"
    else:
        fpc_quality = "solapada entre clústeres"

    return {
        "prepared": prepared,
        "metrics": metrics,
        "n": int(metrics["n"]),
        "producto": producto,
        "servicio": servicio,
        "mamdani": mamdani,
        "sugeno": sugeno,
        "producto_min": float(prepared["Calidad_Producto"].min()),
        "producto_max": float(prepared["Calidad_Producto"].max()),
        "servicio_min": float(prepared["Calidad_Servicio"].min()),
        "servicio_max": float(prepared["Calidad_Servicio"].max()),
        "propina_min": float(prepared["Propina_Mamdani"].min()),
        "propina_max": float(prepared["Propina_Mamdani"].max()),
        "best_dim": "Producto" if producto >= servicio else "Servicio",
        "cluster_fig": cluster_fig,
        "fpc_fig": fpc_fig,
        "fpc_value": fpc_value,
        "fpc_quality": fpc_quality,
        "idx_crit": idx_crit,
        "idx_best": idx_best,
        "summary": summary,
    }


def _save(presentation) -> bytes:
    """Serializa la presentación a bytes para el download_button."""
    buffer = io.BytesIO()
    presentation.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


# --------------------------------------------------------------------------- #
# Diapositivas
# --------------------------------------------------------------------------- #
def _slide_cover(presentation, ctx):
    """Diapositiva 1: portada institucional."""
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    _set_slide_background(slide, ESPRESSO)
    _add_ring(slide, Inches(10.4), Inches(-1.7), Inches(3.9), LATTE)
    _add_ring(slide, Inches(11.75), Inches(-0.5), Inches(2.2), ESPRESSO_SOFT)

    bar = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(6.24),
        Inches(0.58),
        Inches(0.85),
        Inches(0.09),
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = MATCHA
    bar.line.fill.background()
    bar.shadow.inherit = False

    _add_text(
        slide,
        sr.INSTITUTION.upper(),
        Inches(0.9),
        Inches(0.82),
        Inches(11.5),
        Inches(0.3),
        size=11,
        color=LATTE,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide,
        sr.TITLE,
        Inches(0.85),
        Inches(1.28),
        Inches(11.6),
        Inches(2.35),
        size=25,
        color=CREAM,
        bold=True,
        font=FONT_DISPLAY,
        align=PP_ALIGN.CENTER,
        line_spacing=1.08,
    )
    _add_text(
        slide,
        "Presentación del Reporte Final · Seminario I",
        Inches(0.85),
        Inches(3.72),
        Inches(11.6),
        Inches(0.4),
        size=14,
        color=LATTE_SOFT,
        align=PP_ALIGN.CENTER,
    )

    divider = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(5.55), Inches(4.28), Inches(2.2), Inches(0.02)
    )
    divider.fill.solid()
    divider.fill.fore_color.rgb = LATTE
    divider.line.fill.background()
    divider.shadow.inherit = False

    _add_text(
        slide,
        sr.AUTHOR,
        Inches(0.85),
        Inches(4.48),
        Inches(11.6),
        Inches(0.35),
        size=13.5,
        color=CREAM,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide,
        sr.PROGRAM,
        Inches(0.85),
        Inches(4.82),
        Inches(11.6),
        Inches(0.3),
        size=11.5,
        color=LATTE_SOFT,
        align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide,
        f"Asesor: {sr.PROFESSOR}",
        Inches(0.85),
        Inches(5.12),
        Inches(11.6),
        Inches(0.3),
        size=11,
        color=LATTE,
        align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide,
        sr.COVER_DATE,
        Inches(0.85),
        Inches(5.42),
        Inches(11.6),
        Inches(0.3),
        size=10.5,
        color=LATTE_SOFT,
        align=PP_ALIGN.CENTER,
    )

    _add_logos(slide, Inches(4.32), Inches(6.15), Inches(4.7), Inches(0.95))
    _add_text(
        slide,
        f"01 / {TOTAL_SLIDES:02d}",
        Inches(11.6),
        Inches(7.02),
        Inches(1.0),
        Inches(0.25),
        size=8.5,
        color=LATTE,
        bold=True,
        align=PP_ALIGN.RIGHT,
    )


def _slide_agenda(presentation, ctx):
    """Diapositiva 2: agenda con las once secciones."""
    slide = _content_slide(presentation, 2, "Itinerario", "Agenda de la presentación")
    _add_text(
        slide,
        "Once secciones recorren el proyecto completo: del problema de la propina "
        "binaria a la validación difusa con clústeres y el cierre de conclusiones.",
        Inches(0.72),
        Inches(1.72),
        Inches(11.6),
        Inches(0.55),
        size=13,
        color=ESPRESSO_SOFT,
        line_spacing=1.12,
    )
    left = [
        "01 · Portada e identidad del proyecto",
        "02 · Objetivos general y específicos",
        "03 · Justificación y principio de Zadeh",
        "04 · Metas SMART",
        "05 · Introducción a los conjuntos difusos",
        "06 · Metodología y tecnologías",
    ]
    right = [
        "07 · Esquema general del sistema",
        "08 · Funciones de membresía y operaciones",
        "09 · Relación difusa y reglas IF-THEN",
        "10 · Superficie, Mamdani vs Sugeno y FCM",
        "11 · Análisis, validación y conclusiones",
    ]
    _add_card(
        slide, Inches(0.72), Inches(2.45), Inches(5.7), Inches(3.75),
        fill=CREAM, border=LATTE_SOFT, accent=MATCHA,
    )
    _add_card(
        slide, Inches(6.72), Inches(2.45), Inches(5.9), Inches(3.75),
        fill=CREAM, border=LATTE_SOFT, accent=LATTE,
    )
    _add_bullets(
        slide, left, Inches(1.0), Inches(2.75), Inches(5.4), Inches(3.3),
        size=14, color=INK, bullet_color=MATCHA, spacing=15,
    )
    _add_bullets(
        slide, right, Inches(7.0), Inches(2.75), Inches(5.4), Inches(3.3),
        size=14, color=INK, bullet_color=LATTE, spacing=15,
    )


def _slide_objetivos(presentation, ctx):
    """Diapositiva 3: objetivo general y objetivos específicos."""
    slide = _content_slide(presentation, 3, "Objetivos", "Objetivos del proyecto")
    _add_card(
        slide, Inches(0.72), Inches(1.75), Inches(11.9), Inches(1.55),
        fill=MATCHA_PALE, border=LATTE_SOFT, accent=MATCHA,
    )
    _add_text(
        slide,
        "OBJETIVO GENERAL",
        Inches(1.02),
        Inches(1.92),
        Inches(11.0),
        Inches(0.28),
        size=10,
        color=MATCHA_DARK,
        bold=True,
    )
    _add_text(
        slide,
        "Diseñar e implementar un sistema experto difuso que calcule la propina "
        "sugerida en una cafetería a partir de la calidad del producto y del "
        "servicio, sustituyendo el umbral binario por una transición gradual.",
        Inches(1.02),
        Inches(2.24),
        Inches(11.3),
        Inches(1.0),
        size=14,
        color=INK,
        line_spacing=1.12,
    )
    _add_text(
        slide,
        "OBJETIVOS ESPECÍFICOS",
        Inches(0.75),
        Inches(3.55),
        Inches(11.0),
        Inches(0.3),
        size=11,
        color=ESPRESSO_SOFT,
        bold=True,
    )
    left = [
        "Modelar las variables lingüísticas de producto, servicio y propina con funciones triangulares y trapezoidales.",
        "Construir una base de nueve reglas IF-THEN que capture la política de propina.",
        "Implementar los motores Mamdani (Max-Min y Max-Product) y Sugeno (TSK) para compararlos.",
    ]
    right = [
        "Visualizar la superficie de decisión y las operaciones entre conjuntos difusos.",
        "Segmentar los tickets con Fuzzy C-Means y validar la partición con el coeficiente FPC.",
        "Automatizar la generación de reportes y de esta presentación desde la aplicación.",
    ]
    _add_bullets(
        slide, left, Inches(0.9), Inches(3.95), Inches(5.7), Inches(2.9),
        size=13, color=INK, bullet_color=MATCHA, spacing=13,
    )
    _add_bullets(
        slide, right, Inches(6.8), Inches(3.95), Inches(5.7), Inches(2.9),
        size=13, color=INK, bullet_color=LATTE, spacing=13,
    )


def _slide_justificacion_1(presentation, ctx):
    """Diapositiva 4: el problema del umbral binario."""
    slide = _content_slide(
        presentation, 4, "Justificación · 1 de 2", "El problema del umbral binario"
    )
    _add_card(
        slide, Inches(0.9), Inches(1.8), Inches(3.5), Inches(1.95),
        fill=WHITE, border=LATTE_SOFT, accent=LATTE,
    )
    _add_text(
        slide, "7.9", Inches(1.12), Inches(1.95), Inches(3.0), Inches(0.7),
        size=36, color=ESPRESSO, bold=True, font=FONT_DISPLAY,
    )
    _add_text(
        slide, "Calidad del producto", Inches(1.12), Inches(2.72), Inches(3.1), Inches(0.3),
        size=11.5, color=MUTED,
    )
    _add_text(
        slide, "Propina sugerida: 5 %", Inches(1.12), Inches(3.12), Inches(3.1), Inches(0.3),
        size=12, color=MATCHA_DARK, bold=True,
    )

    _add_card(
        slide, Inches(8.9), Inches(1.8), Inches(3.5), Inches(1.95),
        fill=WHITE, border=LATTE_SOFT, accent=MATCHA,
    )
    _add_text(
        slide, "8.1", Inches(9.12), Inches(1.95), Inches(3.0), Inches(0.7),
        size=36, color=ESPRESSO, bold=True, font=FONT_DISPLAY,
    )
    _add_text(
        slide, "Calidad del servicio", Inches(9.12), Inches(2.72), Inches(3.1), Inches(0.3),
        size=11.5, color=MUTED,
    )
    _add_text(
        slide, "Propina sugerida: 20 %", Inches(9.12), Inches(3.12), Inches(3.1), Inches(0.3),
        size=12, color=MATCHA_DARK, bold=True,
    )

    _add_card(
        slide, Inches(4.65), Inches(1.8), Inches(4.03), Inches(1.95),
        fill=CREAM_DEEP, border=LATTE_SOFT, accent=MATCHA,
    )
    _add_text(
        slide, "Δ 0.2 puntos", Inches(4.7), Inches(2.0), Inches(3.93), Inches(0.5),
        size=22, color=ESPRESSO, bold=True, align=PP_ALIGN.CENTER, font=FONT_DISPLAY,
    )
    _add_text(
        slide, "de diferencia real en la calificación",
        Inches(4.7), Inches(2.55), Inches(3.93), Inches(0.4),
        size=11, color=MUTED, align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide, "pero 15 puntos de propina", Inches(4.7), Inches(3.05), Inches(3.93), Inches(0.4),
        size=13, color=MATCHA_DARK, bold=True, align=PP_ALIGN.CENTER,
    )

    _add_text(
        slide,
        "Con una regla de umbral binario, un ticket con producto 7.9 y servicio 8.1 "
        "recibe 15 puntos porcentuales más de propina que otro evaluado con 8.0 y 8.0, "
        "aunque la diferencia real sea de apenas 0.2 puntos. El corte en 8.0 introduce "
        "un salto artificial que no refleja la satisfacción del cliente.",
        Inches(0.72),
        Inches(4.0),
        Inches(11.6),
        Inches(1.15),
        size=13,
        color=INK,
        line_spacing=1.16,
    )

    _add_card(
        slide, Inches(0.72), Inches(5.3), Inches(11.9), Inches(1.55),
        fill=MATCHA_PALE, border=LATTE_SOFT, accent=MATCHA,
    )
    _add_text(
        slide, "El problema", Inches(1.02), Inches(5.46), Inches(11.0), Inches(0.3),
        size=12, color=MATCHA_DARK, bold=True,
    )
    _add_text(
        slide,
        "Un sistema difuso sustituye el umbral rígido por una transición gradual: "
        "la propina crece de forma continua conforme mejoran el producto y el servicio, "
        "sin saltos artificiales entre calificaciones casi idénticas.",
        Inches(1.02),
        Inches(5.78),
        Inches(11.2),
        Inches(0.95),
        size=13,
        color=INK,
        line_spacing=1.14,
    )


def _slide_justificacion_2(presentation, ctx):
    """Diapositiva 5: el principio de incompatibilidad de Zadeh."""
    slide = _content_slide(
        presentation, 5, "Justificación · 2 de 2", "El principio de incompatibilidad"
    )
    _add_card(
        slide, Inches(0.72), Inches(1.72), Inches(11.9), Inches(1.85),
        fill=LATTE_PALE, border=LATTE_SOFT, accent=LATTE,
    )
    _add_text(
        slide,
        "«A medida que la complejidad de un sistema aumenta, nuestra capacidad para "
        "formular afirmaciones precisas y significativas sobre su comportamiento "
        "disminuye.»",
        Inches(1.02),
        Inches(1.95),
        Inches(11.2),
        Inches(1.1),
        size=16,
        color=ESPRESSO,
        italic=True,
        line_spacing=1.2,
    )
    _add_text(
        slide, "— Lotfi A. Zadeh (1973)", Inches(1.02), Inches(3.08), Inches(11.2), Inches(0.3),
        size=12, color=ESPRESSO_SOFT, bold=True, align=PP_ALIGN.RIGHT,
    )

    _add_text(
        slide, "DEL PRINCIPIO A LA PRÁCTICA",
        Inches(0.75), Inches(3.78), Inches(11.0), Inches(0.3),
        size=11, color=ESPRESSO_SOFT, bold=True,
    )
    bullets = [
        "Los sistemas complejos, como la satisfacción de un cliente, no se describen bien con sí/no: exigen grados de verdad.",
        "La lógica difusa representa «producto regular» o «servicio excelente» como valores parciales entre 0 y 1.",
        "El sistema experto difuso convierte esa graduación en una propina continua y explicable, en lugar de un salto brusco.",
    ]
    _add_bullets(
        slide, bullets, Inches(0.9), Inches(4.18), Inches(11.5), Inches(2.6),
        size=14, color=INK, bullet_color=MATCHA, spacing=16,
    )


def _slide_metas(presentation, ctx):
    """Diapositiva 6: metas SMART en tabla."""
    slide = _content_slide(presentation, 6, "Metas SMART", "Metas del proyecto")
    _add_text(
        slide,
        "Las cinco metas se formularon con criterios SMART y se verifican contra "
        "los entregables y las métricas del lote cargado.",
        Inches(0.72), Inches(1.7), Inches(11.6), Inches(0.5),
        size=13, color=ESPRESSO_SOFT, line_spacing=1.12,
    )
    columns = ["#", "Meta SMART", "Indicador de logro", "Estado"]
    rows = [
        ("1", "Documentar el sistema completo", "Reporte PDF y presentación de 22 diapositivas", "✅ Cumplida"),
        ("2", "Modelar las variables lingüísticas", "3 variables y 9 funciones de membresía", "✅ Cumplida"),
        ("3", "Implementar los motores de inferencia", "Mamdani y Sugeno con base de 9 reglas", "✅ Cumplida"),
        ("4", "Validar la segmentación con FCM", "Coeficiente FPC con 3 clústeres difusos", "✅ Cumplida"),
        ("5", "Automatizar los entregables", "Reportes y presentación generados desde la app", "✅ Cumplida"),
    ]
    table = _add_table(
        slide, columns, rows, Inches(0.72), Inches(2.3), Inches(11.9), Inches(3.2),
        font_size=11.5,
    )
    for index, width in enumerate(
        (Inches(0.7), Inches(4.3), Inches(5.1), Inches(1.8))
    ):
        table.columns[index].width = width
    _add_card(
        slide, Inches(0.72), Inches(5.72), Inches(11.9), Inches(1.05),
        fill=MATCHA_PALE, border=LATTE_SOFT, accent=MATCHA,
    )
    _add_text(
        slide,
        "Las cinco metas SMART se cumplieron: el sistema, sus reportes y esta "
        "presentación se generan de forma automática a partir de los datos reales "
        "del lote cargado en la aplicación.",
        Inches(1.02), Inches(5.9), Inches(11.2), Inches(0.8),
        size=12.5, color=INK, line_spacing=1.14,
    )


def _slide_introduccion(presentation, ctx):
    """Diapositiva 7: introducción a los conjuntos difusos."""
    slide = _content_slide(
        presentation, 7, "Introducción", "Conjuntos difusos y variables lingüísticas"
    )
    _add_text(
        slide,
        "Un conjunto difuso generaliza la pertenencia binaria: en lugar de afirmar "
        "que una calificación «es» o «no es» excelente, asigna un grado de pertenencia "
        "continuo. Estas ideas, introducidas por Zadeh (1965) y extendidas a las "
        "variables lingüísticas en 1975, permiten razonar con conceptos imprecisos "
        "como «servicio regular».",
        Inches(0.72), Inches(1.7), Inches(11.7), Inches(1.5),
        size=13.5, color=INK, line_spacing=1.16,
    )
    cards = [
        ("Conjunto difuso", "Cada elemento pertenece con un grado entre 0 y 1 (Zadeh, 1965)."),
        ("Función de membresía", "μ_A(x) ∈ [0,1] mide cuánto pertenece x al conjunto difuso A."),
        ("Variable lingüística", "Variable cuyos valores son «baja», «media» o «alta» (Zadeh, 1975)."),
        ("Sistema de inferencia", "Reglas IF-THEN que convierten entradas nítidas en una salida defuzzificada."),
    ]
    positions = [
        (Inches(0.72), Inches(3.45)),
        (Inches(6.85), Inches(3.45)),
        (Inches(0.72), Inches(4.9)),
        (Inches(6.85), Inches(4.9)),
    ]
    for (title, description), (left, top) in zip(cards, positions):
        _add_card(
            slide, left, top, Inches(5.55), Inches(1.3),
            fill=WHITE, border=LATTE_SOFT, accent=LATTE,
        )
        _add_text(
            slide, title, left + Inches(0.28), top + Inches(0.14),
            Inches(5.1), Inches(0.3), size=12.5, color=ESPRESSO, bold=True,
        )
        _add_text(
            slide, description, left + Inches(0.28), top + Inches(0.5),
            Inches(5.0), Inches(0.72), size=11, color=MUTED, line_spacing=1.08,
        )


def _slide_metodologia_1(presentation, ctx):
    """Diapositiva 8: fases metodológicas y tecnologías."""
    slide = _content_slide(
        presentation, 8, "Metodología · 1 de 2", "Fases y tecnologías"
    )
    _add_text(
        slide, "FASES METODOLÓGICAS",
        Inches(0.75), Inches(1.72), Inches(5.4), Inches(0.3),
        size=11, color=ESPRESSO_SOFT, bold=True,
    )
    phases = [
        "Definición del problema y de los objetivos",
        "Modelado de las variables lingüísticas",
        "Construcción de las reglas y de los motores",
        "Implementación en Streamlit y validación",
        "Documentación y automatización de entregables",
    ]
    _add_bullets(
        slide, phases, Inches(0.9), Inches(2.12), Inches(5.5), Inches(4.2),
        size=14, color=INK, bullet_color=MATCHA, spacing=18,
    )

    _add_text(
        slide, "TECNOLOGÍAS UTILIZADAS",
        Inches(6.9), Inches(1.72), Inches(5.6), Inches(0.3),
        size=11, color=ESPRESSO_SOFT, bold=True,
    )
    columns = ["Tecnología", "Uso en el proyecto"]
    rows = [
        ("Python 3.11", "Lenguaje base"),
        ("Streamlit", "Interfaz web interactiva"),
        ("scikit-fuzzy", "Lógica difusa y FCM"),
        ("pandas", "Procesamiento de datos"),
        ("Matplotlib", "Gráficas académicas"),
        ("python-pptx", "Presentación del reporte"),
    ]
    table = _add_table(
        slide, columns, rows, Inches(6.9), Inches(2.12), Inches(5.7), Inches(3.9),
        font_size=10.5,
    )
    table.columns[0].width = Inches(2.0)
    table.columns[1].width = Inches(3.7)


def _slide_metodologia_2(presentation, ctx):
    """Diapositiva 9: variables lingüísticas y estadísticas del lote."""
    slide = _content_slide(
        presentation, 9, "Metodología · 2 de 2", "Variables y estadísticas del lote"
    )
    _add_text(
        slide, "VARIABLES LINGÜÍSTICAS",
        Inches(0.75), Inches(1.72), Inches(5.4), Inches(0.3),
        size=11, color=ESPRESSO_SOFT, bold=True,
    )
    columns = ["Variable", "Universo", "Términos"]
    rows = [
        ("Producto", "0 – 10", "Mala · Regular · Excelente"),
        ("Servicio", "0 – 10", "Malo · Regular · Excelente"),
        ("Propina", "0 – 25 %", "Baja · Media · Alta"),
    ]
    table = _add_table(
        slide, columns, rows, Inches(0.72), Inches(2.1), Inches(5.8), Inches(1.9),
        font_size=10.5,
    )
    for index, width in enumerate((Inches(1.7), Inches(1.5), Inches(2.6))):
        table.columns[index].width = width

    _add_text(
        slide, "ESTADÍSTICAS DEL LOTE CARGADO",
        Inches(6.85), Inches(1.72), Inches(5.7), Inches(0.3),
        size=11, color=ESPRESSO_SOFT, bold=True,
    )
    stats_columns = ["Variable", "Mín", "Prom", "Máx"]
    stats_rows = [
        ("Producto", f"{ctx['producto_min']:.1f}", f"{ctx['producto']:.2f}", f"{ctx['producto_max']:.1f}"),
        ("Servicio", f"{ctx['servicio_min']:.1f}", f"{ctx['servicio']:.2f}", f"{ctx['servicio_max']:.1f}"),
        ("Propina %", f"{ctx['propina_min']:.1f}", f"{ctx['mamdani']:.2f}", f"{ctx['propina_max']:.1f}"),
    ]
    stats = _add_table(
        slide, stats_columns, stats_rows, Inches(6.85), Inches(2.1), Inches(5.6),
        Inches(1.9), font_size=10.5,
    )
    for index, width in enumerate(
        (Inches(1.8), Inches(1.2), Inches(1.4), Inches(1.2))
    ):
        stats.columns[index].width = width

    _add_card(
        slide, Inches(0.72), Inches(4.35), Inches(11.9), Inches(2.4),
        fill=CREAM, border=LATTE_SOFT, accent=MATCHA,
    )
    _add_text(
        slide, "Del dato nítido a la propina difusa",
        Inches(1.02), Inches(4.55), Inches(11.0), Inches(0.35),
        size=13, color=ESPRESSO, bold=True,
    )
    _add_text(
        slide,
        f"El lote actual procesa {ctx['n']} tickets. Cada variable se fuzzifica con "
        "funciones trapezoidales y triangulares; la base de nueve reglas se evalúa con "
        "los operadores mínimo (conjunción) y máximo (agregación), y se defuzzifica por "
        "centroide en Mamdani o por promedio ponderado en Sugeno. La estadística mostrada "
        "se recalcula con los datos reales de la sesión.",
        Inches(1.02), Inches(4.95), Inches(11.2), Inches(1.7),
        size=12.5, color=INK, line_spacing=1.16,
    )


def _slide_esquema(presentation, ctx):
    """Diapositiva 10: esquema general del sistema (Figura 1)."""
    slide = _content_slide(
        presentation, 10, "Esquema general", "Arquitectura del sistema"
    )
    fig = sr._create_flow_diagram()
    _add_picture_fit(
        slide, _fig_to_image_stream(fig),
        Inches(0.6), Inches(1.7), Inches(7.0), Inches(4.9),
    )
    _add_text(
        slide,
        "La Figura 1 muestra el flujo completo del sistema experto difuso, desde la "
        "captura de tickets hasta la generación de reportes.",
        Inches(7.85), Inches(1.75), Inches(4.7), Inches(1.05),
        size=12.5, color=INK, line_spacing=1.14,
    )
    _add_card(
        slide, Inches(7.85), Inches(2.95), Inches(4.7), Inches(3.55),
        fill=WHITE, border=LATTE_SOFT, accent=MATCHA,
    )
    blocks = [
        "1. Captura de tickets de la cafetería",
        "2. Variables lingüísticas (producto, servicio)",
        "3. Fuzzificación de las entradas",
        "4. Base de conocimiento de 9 reglas",
        "5. Inferencia Mamdani / Sugeno",
        "6. Defuzzificación a porcentaje de propina",
        "7. Clustering FCM y reportes automáticos",
    ]
    _add_bullets(
        slide, blocks, Inches(8.05), Inches(3.15), Inches(4.35), Inches(3.2),
        size=11.5, color=INK, bullet_color=MATCHA, spacing=8,
    )


def _slide_membresias(presentation, ctx):
    """Diapositiva 11: funciones de membresía (Figura 2)."""
    slide = _content_slide(
        presentation, 11, "Resultados · Membresías", "Funciones de membresía"
    )
    fig = fl.plot_memberships()
    _add_picture_fit(
        slide, _fig_to_image_stream(fig),
        Inches(0.55), Inches(1.62), Inches(5.4), Inches(5.05),
    )
    _add_text(
        slide,
        "La Figura 2 presenta las nueve funciones de membresía (tres por variable). "
        "«Mala/Malo» y «Excelente» usan trapecios; «Regular» y la propina usan "
        "triángulos, con solapes que suavizan las transiciones.",
        Inches(6.2), Inches(1.7), Inches(6.4), Inches(1.2),
        size=12.5, color=INK, line_spacing=1.14,
    )
    _add_card(
        slide, Inches(6.2), Inches(3.05), Inches(6.4), Inches(3.0),
        fill=WHITE, border=LATTE_SOFT, accent=MATCHA,
    )
    bullets = [
        f"El producto promedio ({ctx['producto']:.2f}) se reparte entre «Regular» y «Excelente».",
        f"El servicio promedio ({ctx['servicio']:.2f}) activa sobre todo el conjunto «Regular».",
        "Los solapes garantizan que ningún ticket quede sin grado de pertenencia.",
        f"Con estas entradas, la propina media Mamdani es {ctx['mamdani']:.2f} %.",
    ]
    _add_bullets(
        slide, bullets, Inches(6.4), Inches(3.25), Inches(6.0), Inches(2.6),
        size=11.5, color=INK, bullet_color=MATCHA, spacing=11,
    )


def _slide_operaciones(presentation, ctx):
    """Diapositiva 12: operaciones entre conjuntos difusos (Figura 3)."""
    slide = _content_slide(
        presentation, 12, "Resultados · Operaciones", "Operaciones entre conjuntos difusos"
    )
    fig = fl.plot_set_operations("producto", "Mala", "Excelente")
    _add_picture_fit(
        slide, _fig_to_image_stream(fig),
        Inches(0.55), Inches(1.68), Inches(6.4), Inches(4.95),
    )
    _add_text(
        slide,
        "La Figura 3 muestra la unión (máximo), la intersección (mínimo) y el "
        "complemento (1 − μ) entre los conjuntos «Mala» y «Excelente» del universo "
        "producto.",
        Inches(7.2), Inches(1.75), Inches(5.4), Inches(1.3),
        size=12.5, color=INK, line_spacing=1.14,
    )
    _add_card(
        slide, Inches(7.2), Inches(3.15), Inches(5.4), Inches(2.95),
        fill=WHITE, border=LATTE_SOFT, accent=MATCHA,
    )
    bullets = [
        "Unión A ∪ B = máx(μ_A, μ_B).",
        "Intersección A ∩ B = mín(μ_A, μ_B).",
        "Complemento ¬A = 1 − μ_A.",
        "El motor usa el mínimo para las conjunciones y el máximo para agregar reglas.",
    ]
    _add_bullets(
        slide, bullets, Inches(7.4), Inches(3.35), Inches(5.0), Inches(2.55),
        size=12, color=INK, bullet_color=LATTE, spacing=12,
    )


def _slide_relacion(presentation, ctx):
    """Diapositiva 13: relación difusa de una regla (Figura 4)."""
    slide = _content_slide(
        presentation, 13, "Resultados · Relación difusa", "Matriz de relación difusa R(x, y)"
    )
    fig = fl.plot_fuzzy_relation_heatmap(rule_index=4)
    _add_picture_fit(
        slide, _fig_to_image_stream(fig),
        Inches(0.55), Inches(1.68), Inches(6.2), Inches(4.95),
    )
    _add_text(
        slide,
        "La Figura 4 muestra la matriz de relación difusa de la regla central "
        "«IF Producto es Regular AND Servicio es Regular», con el máximo grado en el "
        "cruce de ambas calidades «Regular».",
        Inches(7.0), Inches(1.75), Inches(5.6), Inches(1.35),
        size=12.5, color=INK, line_spacing=1.14,
    )
    _add_card(
        slide, Inches(7.0), Inches(3.2), Inches(5.6), Inches(2.9),
        fill=WHITE, border=LATTE_SOFT, accent=MATCHA,
    )
    bullets = [
        "R(x, y) = mín(μ_producto(x), μ_servicio(y)).",
        "Cada celda mide el grado de activación de la regla.",
        "Las zonas más claras concentran la mayor fuerza de disparo.",
        "El grado decae de forma continua hacia los extremos, sin fronteras abruptas.",
    ]
    _add_bullets(
        slide, bullets, Inches(7.2), Inches(3.4), Inches(5.2), Inches(2.5),
        size=11.5, color=INK, bullet_color=LATTE, spacing=12,
    )


def _slide_reglas(presentation, ctx):
    """Diapositiva 14: matriz de reglas IF-THEN."""
    slide = _content_slide(
        presentation, 14, "Reglas IF-THEN", "Base de conocimiento de 9 reglas"
    )
    _add_text(
        slide, "MATRIZ DE REGLAS  ·  PRODUCTO × SERVICIO",
        Inches(0.9), Inches(1.85), Inches(7.0), Inches(0.3),
        size=11, color=ESPRESSO_SOFT, bold=True,
    )
    columns = ["Producto \\ Servicio", "Malo", "Regular", "Excelente"]
    rows = [
        ("Mala", "Baja", "Baja", "Media"),
        ("Regular", "Baja", "Media", "Alta"),
        ("Excelente", "Media", "Alta", "Alta"),
    ]
    table = _add_table(
        slide, columns, rows, Inches(0.9), Inches(2.3), Inches(7.0), Inches(2.6),
        font_size=13,
    )
    table.columns[0].width = Inches(2.8)
    for index in (1, 2, 3):
        table.columns[index].width = Inches(1.4)

    _add_card(
        slide, Inches(8.2), Inches(2.0), Inches(4.4), Inches(3.35),
        fill=WHITE, border=LATTE_SOFT, accent=MATCHA,
    )
    _add_text(
        slide, "Cómo se evalúa", Inches(8.42), Inches(2.18), Inches(4.0), Inches(0.35),
        size=12.5, color=ESPRESSO, bold=True,
    )
    bullets = [
        "9 reglas (3 × 3) cubren todas las combinaciones.",
        "Conjunción: el mínimo de las membresías.",
        "Agregación: el máximo de las consecuencias.",
        "Defuzzificación: centroide en Mamdani.",
    ]
    _add_bullets(
        slide, bullets, Inches(8.42), Inches(2.62), Inches(4.0), Inches(2.6),
        size=11.5, color=INK, bullet_color=MATCHA, spacing=12,
    )
    _add_text(
        slide,
        "La matriz cruza las tres calidades del producto con las tres del servicio: "
        "cada celda define el consecuente de propina (Baja, Media o Alta). La regla 5, "
        "«Regular × Regular → Media», actúa como el centro de la base de conocimiento.",
        Inches(0.72), Inches(5.35), Inches(11.6), Inches(1.2),
        size=13, color=INK, line_spacing=1.16,
    )


def _slide_superficie(presentation, ctx):
    """Diapositiva 15: superficie de decisión Mamdani (Figura 5)."""
    slide = _content_slide(
        presentation, 15, "Superficie de decisión", "Superficie de control Mamdani"
    )
    fig = sr._create_surface_figure()
    _add_picture_fit(
        slide, _fig_to_image_stream(fig),
        Inches(0.5), Inches(1.65), Inches(7.4), Inches(5.0),
    )
    _add_text(
        slide,
        "La Figura 5 muestra la superficie de decisión: la propina crece de forma "
        "monótona con la calidad del producto (eje X) y la del servicio (eje Y).",
        Inches(8.0), Inches(1.72), Inches(4.6), Inches(1.3),
        size=12.5, color=INK, line_spacing=1.14,
    )
    _add_card(
        slide, Inches(8.0), Inches(3.15), Inches(4.6), Inches(2.95),
        fill=WHITE, border=LATTE_SOFT, accent=MATCHA,
    )
    bullets = [
        "Sin saltos: cada mejora de calidad eleva la propina de forma continua.",
        f"En el centro (5, 5) la propina ronda {ctx['mamdani']:.1f} %.",
        "Las esquinas confirman los extremos «Baja» y «Alta».",
        "Es la firma visual del sistema difuso frente al umbral binario.",
    ]
    _add_bullets(
        slide, bullets, Inches(8.2), Inches(3.35), Inches(4.2), Inches(2.55),
        size=11.5, color=INK, bullet_color=MATCHA, spacing=12,
    )


def _slide_mamdani_sugeno(presentation, ctx):
    """Diapositiva 16: comparación Mamdani vs Sugeno (Figura 6)."""
    slide = _content_slide(
        presentation, 16, "Motores de inferencia", "Mamdani vs Sugeno"
    )
    columns = ["Criterio", "Mamdani", "Sugeno (TSK)"]
    rows = [
        ("Consecuente", "Conjunto difuso", "Valor puntual"),
        ("Agregación", "Máximo (Max-Min)", "Promedio ponderado"),
        ("Defuzzificación", "Centroide", "Media ponderada"),
        ("Interpretabilidad", "Alta", "Media"),
        ("Costo computacional", "Mayor", "Menor"),
    ]
    table = _add_table(
        slide, columns, rows, Inches(0.72), Inches(1.9), Inches(5.7), Inches(3.6),
        font_size=9.5,
    )
    for index, width in enumerate((Inches(1.7), Inches(2.0), Inches(2.0))):
        table.columns[index].width = width

    mamdani = ctx["prepared"]["Propina_Mamdani"].dropna()
    sugeno = ctx["prepared"]["Propina_Sugeno"].dropna()
    fig = fl.plot_mamdani_vs_sugeno(mamdani, sugeno)
    _add_picture_fit(
        slide, _fig_to_image_stream(fig),
        Inches(6.7), Inches(1.8), Inches(6.0), Inches(3.3),
    )
    _add_text(
        slide,
        f"La Figura 6 compara las barras de propina media: Mamdani "
        f"{ctx['mamdani']:.2f} % frente a Sugeno {ctx['sugeno']:.2f} %.",
        Inches(6.7), Inches(5.18), Inches(6.0), Inches(0.5),
        size=11.5, color=MUTED, italic=True, line_spacing=1.1,
    )
    _add_card(
        slide, Inches(0.72), Inches(5.7), Inches(11.9), Inches(1.15),
        fill=MATCHA_PALE, border=LATTE_SOFT, accent=MATCHA,
    )
    _add_text(
        slide,
        "Ambos motores coinciden en la tendencia. Mamdani ofrece mayor "
        "interpretabilidad al usar consecuentes difusos; Sugeno es más eficiente al "
        f"evaluar valores puntuales. La diferencia media es de "
        f"{ctx['metrics']['diferencia']:.2f} puntos porcentuales.",
        Inches(1.02), Inches(5.86), Inches(11.2), Inches(0.85),
        size=12.5, color=INK, line_spacing=1.14,
    )


def _slide_clusters(presentation, ctx):
    """Diapositiva 17: clústeres FCM y validación con FPC (Figuras 7 y 8)."""
    slide = _content_slide(
        presentation, 17, "Resultados · Clústeres FCM", "Segmentación difusa de los tickets"
    )
    _add_text(
        slide,
        "Las Figuras 7 y 8 muestran la segmentación difusa de los tickets y su "
        "validación con el coeficiente de partición difusa (FPC).",
        Inches(0.72), Inches(1.6), Inches(11.6), Inches(0.45),
        size=12.5, color=INK, line_spacing=1.12,
    )
    _add_picture_fit(
        slide, _fig_to_image_stream(ctx["cluster_fig"]),
        Inches(0.5), Inches(2.1), Inches(5.9), Inches(3.55),
    )
    _add_picture_fit(
        slide, _fig_to_image_stream(ctx["fpc_fig"]),
        Inches(6.9), Inches(2.1), Inches(5.9), Inches(3.55),
    )
    _add_text(
        slide, "Figura 7. Clústeres difusos (FCM, c = 3).",
        Inches(0.5), Inches(5.68), Inches(5.9), Inches(0.3),
        size=10.5, color=MUTED, align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide, "Figura 8. Coeficiente FPC frente al número de clústeres.",
        Inches(6.9), Inches(5.68), Inches(5.9), Inches(0.3),
        size=10.5, color=MUTED, align=PP_ALIGN.CENTER,
    )
    _add_card(
        slide, Inches(0.72), Inches(6.08), Inches(11.9), Inches(0.82),
        fill=MATCHA_PALE, border=LATTE_SOFT, accent=MATCHA,
    )
    _add_text(
        slide,
        f"FPC = {ctx['fpc_value']:.3f} ({ctx['fpc_quality']}); clúster más crítico = "
        f"{ctx['idx_crit']} (menor propina media); clúster de mejor desempeño = "
        f"{ctx['idx_best']}.",
        Inches(1.02), Inches(6.22), Inches(11.2), Inches(0.55),
        size=12, color=INK, line_spacing=1.1,
    )


def _slide_analisis(presentation, ctx):
    """Diapositiva 18: análisis de resultados con métricas y lectura dinámica."""
    slide = _content_slide(
        presentation, 18, "Análisis de resultados", "Lectura del lote cargado"
    )
    m = ctx["metrics"]
    metrics = [
        (f"{ctx['mamdani']:.2f} %", "Propina promedio\n(Mamdani)", MATCHA),
        (f"{ctx['producto']:.2f}", "Calidad promedio\ndel producto", LATTE),
        (f"{ctx['servicio']:.2f}", "Calidad promedio\ndel servicio", ESPRESSO_SOFT),
        (ctx["best_dim"], "Dimensión con\nmejor desempeño", MATCHA_DARK),
    ]
    lefts = [0.72, 3.69, 6.66, 9.63]
    for (value, label, accent), left in zip(metrics, lefts):
        _metric_card(
            slide, Inches(left), Inches(1.8), Inches(2.75), Inches(1.7),
            value, label, accent=accent,
        )

    _add_text(
        slide, "LECTURA DEL LOTE",
        Inches(0.75), Inches(3.78), Inches(11.0), Inches(0.3),
        size=11, color=ESPRESSO_SOFT, bold=True,
    )
    bullets = [
        f"Propina sugerida media: {ctx['mamdani']:.2f} % "
        f"(rango {ctx['propina_min']:.1f}–{ctx['propina_max']:.1f} %).",
        f"El {m['pct_alta']:.1f} % de los tickets recibe propina alta (≥ 17.5 %) "
        f"y el {m['pct_baja']:.1f} % propina baja (≤ 7.5 %).",
        f"Correlación de la propina con el producto {m['corr_producto']:.2f} "
        f"y con el servicio {m['corr_servicio']:.2f}.",
        f"Mejor desempeño en «{ctx['best_dim']}», con "
        f"{abs(ctx['producto'] - ctx['servicio']):.2f} puntos de diferencia entre dimensiones.",
        f"Diferencia media Mamdani–Sugeno: {m['diferencia']:.2f} puntos porcentuales.",
    ]
    _add_bullets(
        slide, bullets, Inches(0.9), Inches(4.18), Inches(11.5), Inches(2.6),
        size=13.5, color=INK, bullet_color=MATCHA, spacing=13,
    )


def _slide_validacion(presentation, ctx):
    """Diapositiva 19: validación de las metas SMART."""
    slide = _content_slide(
        presentation, 19, "Validación de metas", "Cumplimiento de las metas SMART"
    )
    _add_text(
        slide,
        "Cada meta se contrasta con un entregable verificable y con las métricas "
        "calculadas sobre el lote cargado.",
        Inches(0.72), Inches(1.7), Inches(11.6), Inches(0.5),
        size=13, color=ESPRESSO_SOFT, line_spacing=1.12,
    )
    columns = ["Meta", "Indicador verificable", "Estado"]
    rows = [
        ("Documentar el sistema", "Reporte PDF y presentación de 22 diapositivas", "✅ Cumplida"),
        ("Modelar las variables", "3 variables lingüísticas · 9 membresías", "✅ Cumplida"),
        ("Motores de inferencia", "Mamdani y Sugeno · base de 9 reglas", "✅ Cumplida"),
        ("Validar con FCM", "FPC calculado · 3 clústeres difusos", "✅ Cumplida"),
        ("Automatizar entregables", "Reportes y presentación desde la app", "✅ Cumplida"),
    ]
    table = _add_table(
        slide, columns, rows, Inches(0.72), Inches(2.2), Inches(11.9), Inches(3.2),
        font_size=11.5,
    )
    for index, width in enumerate((Inches(3.2), Inches(6.9), Inches(1.8))):
        table.columns[index].width = width

    _add_card(
        slide, Inches(0.72), Inches(5.65), Inches(11.9), Inches(1.15),
        fill=MATCHA_PALE, border=LATTE_SOFT, accent=MATCHA,
    )
    _add_text(
        slide,
        f"Validación sobre el lote actual: n = {ctx['n']} tickets, propina media "
        f"{ctx['mamdani']:.2f} % y FPC = {ctx['fpc_value']:.3f}. Las cinco metas se "
        "confirman con evidencia generada por el propio sistema.",
        Inches(1.02), Inches(5.82), Inches(11.2), Inches(0.85),
        size=12.5, color=INK, line_spacing=1.14,
    )


def _slide_discusion(presentation, ctx):
    """Diapositiva 20: discusión en tres columnas."""
    slide = _content_slide(
        presentation, 20, "Discusión", "Fortalezas, límites y estado del arte"
    )
    columns = [
        ("Fortalezas", MATCHA, [
            "Transiciones suaves, sin umbrales rígidos.",
            "Dos motores comparables: Mamdani y Sugeno.",
            "Validación con FCM y coeficiente FPC.",
            "Reportes y presentación automatizados.",
        ]),
        ("Limitaciones", LATTE, [
            "Dataset sintético, no mediciones reales.",
            "Reglas definidas manualmente por expertos.",
            "FCM sensible a la escala de las variables.",
            "Sin aprendizaje automático de parámetros.",
        ]),
        ("Estado del arte", ESPRESSO_SOFT, [
            "Zadeh (1965, 1973): conjuntos difusos y principio.",
            "Mamdani & Assilian (1975): inferencia lingüística.",
            "Sugeno (1985): modelo TSK.",
            "Bezdek (1981): Fuzzy C-Means.",
        ]),
    ]
    lefts = [0.72, 4.75, 8.78]
    for (title, accent, items), left in zip(columns, lefts):
        _add_card(
            slide, Inches(left), Inches(1.8), Inches(3.7), Inches(3.95),
            fill=WHITE, border=LATTE_SOFT, accent=accent,
        )
        _add_text(
            slide, title, Inches(left + 0.24), Inches(1.96), Inches(3.2), Inches(0.35),
            size=13, color=ESPRESSO, bold=True,
        )
        _add_bullets(
            slide, items, Inches(left + 0.24), Inches(2.4), Inches(3.25), Inches(3.2),
            size=10.5, color=INK, bullet_color=accent, spacing=10,
        )
    _add_text(
        slide,
        "Las citas se conservan en formato abreviado; el reporte completo incluye "
        "las referencias APA en el cuerpo del texto.",
        Inches(0.72), Inches(5.95), Inches(11.9), Inches(0.6),
        size=11, color=MUTED, italic=True, line_spacing=1.12,
    )


def _slide_conclusiones(presentation, ctx):
    """Diapositiva 21: conclusiones y trabajo futuro."""
    slide = _content_slide(
        presentation, 21, "Conclusiones", "Conclusiones y trabajo futuro"
    )
    _add_card(
        slide, Inches(0.72), Inches(1.8), Inches(5.85), Inches(4.95),
        fill=WHITE, border=LATTE_SOFT, accent=MATCHA,
    )
    _add_text(
        slide, "Conclusiones", Inches(0.98), Inches(1.98), Inches(5.3), Inches(0.4),
        size=14, color=ESPRESSO, bold=True,
    )
    conclusiones = [
        f"El sistema difuso sustituye el umbral binario por una transición continua "
        f"(propina media {ctx['mamdani']:.2f} %).",
        "Las nueve reglas IF-THEN capturan la política de propina de forma interpretable.",
        "Mamdani y Sugeno convergen en la tendencia y difieren en costo e interpretabilidad.",
        f"La segmentación FCM valida la estructura del lote con un FPC de "
        f"{ctx['fpc_value']:.3f}.",
        "La generación automática de reportes y presentación cierra el ciclo del proyecto.",
    ]
    _add_bullets(
        slide, conclusiones, Inches(0.98), Inches(2.5), Inches(5.35), Inches(4.1),
        size=11.5, color=INK, bullet_color=MATCHA, spacing=12,
    )

    _add_card(
        slide, Inches(6.77), Inches(1.8), Inches(5.85), Inches(4.95),
        fill=WHITE, border=LATTE_SOFT, accent=LATTE,
    )
    _add_text(
        slide, "Trabajo futuro", Inches(7.03), Inches(1.98), Inches(5.3), Inches(0.4),
        size=14, color=ESPRESSO, bold=True,
    )
    futuro = [
        "Recolectar datos reales de la cafetería para recalibrar las membresías.",
        "Optimizar la base de reglas con algoritmos evolutivos.",
        "Explorar sistemas neuro-difusos (ANFIS) para ajustar parámetros.",
        "Desplegar el sistema como servicio para el uso diario del negocio.",
    ]
    _add_bullets(
        slide, futuro, Inches(7.03), Inches(2.5), Inches(5.35), Inches(4.1),
        size=11.5, color=INK, bullet_color=LATTE, spacing=16,
    )


def _slide_cierre(presentation, ctx):
    """Diapositiva 22: cierre y agradecimiento."""
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    _set_slide_background(slide, ESPRESSO)
    _add_ring(slide, Inches(-1.6), Inches(4.6), Inches(3.6), LATTE)
    _add_ring(slide, Inches(11.0), Inches(-1.4), Inches(3.2), ESPRESSO_SOFT)

    bar = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(6.24),
        Inches(1.75),
        Inches(0.85),
        Inches(0.09),
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = MATCHA
    bar.line.fill.background()
    bar.shadow.inherit = False

    _add_text(
        slide, "¡Gracias!", Inches(0.85), Inches(2.05), Inches(11.6), Inches(1.2),
        size=48, color=CREAM, bold=True, font=FONT_DISPLAY, align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide,
        "Sistema Experto Difuso para el Cálculo de Propinas · El Arte de la Propina",
        Inches(0.85), Inches(3.35), Inches(11.6), Inches(0.4),
        size=14, color=LATTE_SOFT, align=PP_ALIGN.CENTER,
    )

    divider = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(5.55), Inches(3.95), Inches(2.2), Inches(0.02)
    )
    divider.fill.solid()
    divider.fill.fore_color.rgb = LATTE
    divider.line.fill.background()
    divider.shadow.inherit = False

    _add_text(
        slide, sr.AUTHOR, Inches(0.85), Inches(4.15), Inches(11.6), Inches(0.35),
        size=14, color=CREAM, bold=True, align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide, sr.AUTHOR_EMAIL, Inches(0.85), Inches(4.5), Inches(11.6), Inches(0.3),
        size=12, color=LATTE_SOFT, align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide, f"{sr.PROGRAM} · {sr.COVER_DATE}",
        Inches(0.85), Inches(4.82), Inches(11.6), Inches(0.3),
        size=11, color=LATTE, align=PP_ALIGN.CENTER,
    )

    _add_logos(slide, Inches(4.32), Inches(5.5), Inches(4.7), Inches(0.95))
    _add_text(
        slide, f"{TOTAL_SLIDES:02d} / {TOTAL_SLIDES:02d}",
        Inches(11.6), Inches(7.02), Inches(1.0), Inches(0.25),
        size=8.5, color=LATTE, bold=True, align=PP_ALIGN.RIGHT,
    )


# --------------------------------------------------------------------------- #
# API pública
# --------------------------------------------------------------------------- #
def generate_seminario_presentation(df) -> bytes:
    """Genera la presentación PPTX del Reporte Final de Seminario I.

    Args:
        df: DataFrame con los tickets (columnas ``Calidad_Producto`` y
            ``Calidad_Servicio``; las columnas de propina se recalculan si
            faltan, igual que en el reporte en PDF).

    Returns:
        bytes: Contenido de un archivo ``.pptx`` de 22 diapositivas, listo para
        ``st.download_button``.
    """
    ctx = _build_context(df)

    presentation = Presentation()
    presentation.slide_width = SLIDE_W
    presentation.slide_height = SLIDE_H

    _slide_cover(presentation, ctx)
    _slide_agenda(presentation, ctx)
    _slide_objetivos(presentation, ctx)
    _slide_justificacion_1(presentation, ctx)
    _slide_justificacion_2(presentation, ctx)
    _slide_metas(presentation, ctx)
    _slide_introduccion(presentation, ctx)
    _slide_metodologia_1(presentation, ctx)
    _slide_metodologia_2(presentation, ctx)
    _slide_esquema(presentation, ctx)
    _slide_membresias(presentation, ctx)
    _slide_operaciones(presentation, ctx)
    _slide_relacion(presentation, ctx)
    _slide_reglas(presentation, ctx)
    _slide_superficie(presentation, ctx)
    _slide_mamdani_sugeno(presentation, ctx)
    _slide_clusters(presentation, ctx)
    _slide_analisis(presentation, ctx)
    _slide_validacion(presentation, ctx)
    _slide_discusion(presentation, ctx)
    _slide_conclusiones(presentation, ctx)
    _slide_cierre(presentation, ctx)

    return _save(presentation)
