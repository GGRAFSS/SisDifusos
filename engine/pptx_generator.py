"""Generación de la presentación de SisDifusos en PPTX y PDF.

La presentación adopta el lenguaje visual de un menú de cafetería: fondos
crema o blancos alternados, títulos espresso, acentos latte y detalles matcha.
Las gráficas y los datos preparados se reutilizan desde
:mod:`engine.report_generator` para que el reporte y las diapositivas cuenten
la misma historia con las mismas cifras.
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
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm, inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as pdf_canvas
from reportlab.platypus import Paragraph
from xml.sax.saxutils import escape

from . import fuzzy_clustering as fc
from . import fuzzy_logic as fl
from . import report_generator as rg

# --------------------------------------------------------------------------- #
# Identidad visual
# --------------------------------------------------------------------------- #
ESPRESSO = RGBColor(0x3E, 0x27, 0x23)
ESPRESSO_SOFT = RGBColor(0x5D, 0x40, 0x37)
CREAM = RGBColor(0xFD, 0xFB, 0xF7)
CREAM_DEEP = RGBColor(0xF5, 0xEF, 0xE6)
LATTE = RGBColor(0xD4, 0xA3, 0x73)
LATTE_SOFT = RGBColor(0xEA, 0xD8, 0xC2)
LATTE_PALE = RGBColor(0xF3, 0xE6, 0xD6)
MATCHA = RGBColor(0x4C, 0xAF, 0x50)
MATCHA_DARK = RGBColor(0x2E, 0x7D, 0x32)
INK = RGBColor(0x2B, 0x1B, 0x17)
MUTED = RGBColor(0x7A, 0x62, 0x58)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MATCHA_PALE = RGBColor(0xE8, 0xF5, 0xE9)

FONT_DISPLAY = "Segoe UI"
FONT_BODY = "Segoe UI"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
TOTAL_SLIDES = 18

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


def _add_picture_fit(slide, stream, left, top, max_width, max_height):
    """Inserta una imagen ajustada a una caja y devuelve sus dimensiones."""
    stream.seek(0)
    with PILImage.open(stream) as image:
        width, height = image.size
    stream.seek(0)
    draw_width, draw_height = _fit_size(
        width, height, max_width, max_height
    )
    x = left + (max_width - draw_width) / 2
    y = top + (max_height - draw_height) / 2
    return slide.shapes.add_picture(
        stream, x, y, width=draw_width, height=draw_height
    )


def _add_logos(slide, left, top, width, height):
    """Coloca ambos logotipos institucionales en una tarjeta blanca."""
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
            pixels_w,
            pixels_h,
            slot_width * 0.70,
            height * 0.70,
        )
        x = left + slot_width * index + (slot_width - draw_w) / 2
        y = top + (height - draw_h) / 2
        slide.shapes.add_picture(path, x, y, width=draw_w, height=draw_h)


def _add_cover_logos(slide, right, bottom, logo_width=Cm(1.2)):
    """Coloca los logos pequeños en la esquina inferior derecha."""
    logos = [path for path in (LOGO_TECNM, LOGO_MAESTRIA) if os.path.isfile(path)]
    if not logos:
        return

    card_width = Cm(3.4)
    card_height = Cm(1.8)
    card_left = right - card_width
    card_top = bottom - card_height
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        card_left,
        card_top,
        card_width,
        card_height,
    )
    card.fill.solid()
    card.fill.fore_color.rgb = CREAM
    card.line.color.rgb = LATTE
    card.line.width = Pt(0.7)
    card.shadow.inherit = False

    gap = Cm(0.3)
    sizes = []
    for path in logos:
        with PILImage.open(path) as image:
            pixels_w, pixels_h = image.size
        sizes.append(
            _fit_size(pixels_w, pixels_h, logo_width, Cm(1.55))
        )

    total_width = sum(width for width, _ in sizes) + gap * (len(sizes) - 1)
    x = card_left + (card_width - total_width) / 2
    for path, (draw_w, draw_h) in zip(logos, sizes):
        y = card_top + (card_height - draw_h) / 2
        slide.shapes.add_picture(path, x, y, width=draw_w, height=draw_h)
        x += draw_w + gap


# --------------------------------------------------------------------------- #
# Utilidades de texto y composición PPTX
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


def _add_slide_title(slide, spec, index):
    """Dibuja kicker, título, regla y numeración de la diapositiva."""
    _add_text(
        slide,
        spec["kicker"].upper(),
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
        spec["title"],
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


def _add_footer(slide, index, dark=False):
    """Dibuja el pie de la diapositiva."""
    color = LATTE_SOFT if dark else MUTED
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(0.72),
        Inches(7.08),
        Inches(11.9),
        Inches(0.008),
    )
    line.fill.solid()
    line.fill.fore_color.rgb = LATTE if dark else LATTE_SOFT
    line.line.fill.background()
    line.shadow.inherit = False
    _add_text(
        slide,
        "SisDifusos · El Arte de la Propina",
        Inches(0.72),
        Inches(7.14),
        Inches(7.5),
        Inches(0.2),
        size=7.5,
        color=color,
    )
    _add_text(
        slide,
        f"Menú de conocimiento · {index:02d}",
        Inches(9.2),
        Inches(7.14),
        Inches(3.4),
        Inches(0.2),
        size=7.5,
        color=color,
        align=PP_ALIGN.RIGHT,
    )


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


# --------------------------------------------------------------------------- #
# Plantillas de diapositiva PPTX
# --------------------------------------------------------------------------- #
def _render_cover_pptx(slide, spec, metrics):
    """Construye la portada de la presentación."""
    _set_slide_background(slide, ESPRESSO)
    _add_ring(slide, Inches(10.4), Inches(4.8), Inches(2.4), LATTE)
    _add_ring(slide, Inches(11.0), Inches(5.4), Inches(1.2), LATTE)
    _add_text(
        slide,
        "SISDIFUSOS · MENÚ DE CONOCIMIENTO",
        Inches(0.85),
        Inches(0.58),
        Inches(11.63),
        Inches(0.35),
        size=11,
        color=LATTE,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide,
        "☕ SisDifusos",
        Inches(0.85),
        Inches(1.18),
        Inches(11.63),
        Inches(1.1),
        size=52,
        color=CREAM,
        bold=True,
        font=FONT_DISPLAY,
        align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide,
        "El Arte de la Propina",
        Inches(0.85),
        Inches(2.28),
        Inches(11.63),
        Inches(0.7),
        size=31,
        color=LATTE,
        italic=True,
        font=FONT_DISPLAY,
        align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide,
        "Sistema difuso para estimar propinas a partir de la calidad "
        "del producto y del servicio en una cafetería.",
        Inches(2.17),
        Inches(3.05),
        Inches(9.0),
        Inches(0.85),
        size=15,
        color=CREAM_DEEP,
        align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide,
        f"{rg.SUBJECT} · Unidades 1 a 5\n"
        f"Autor: {rg.AUTHOR} · {rg.EMAIL}\n"
        f"Docente: {rg.PROFESSOR}\n"
        f"{metrics['n']:,} tickets analizados",
        Inches(1.87),
        Inches(4.05),
        Inches(9.6),
        Inches(1.2),
        size=12,
        color=CREAM_DEEP,
        line_spacing=1.35,
        align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide,
        "01 / 18",
        Inches(11.55),
        Inches(0.6),
        Inches(1.0),
        Inches(0.3),
        size=10,
        color=LATTE,
        bold=True,
        align=PP_ALIGN.RIGHT,
    )
    _add_cover_logos(slide, Inches(12.72), Inches(7.08))
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(5.57),
        Inches(5.58),
        Inches(2.2),
        Inches(0.045),
    )
    line.fill.solid()
    line.fill.fore_color.rgb = MATCHA
    line.line.fill.background()
    line.shadow.inherit = False


def _render_closing_pptx(slide, spec, metrics):
    """Construye la diapositiva de cierre."""
    _set_slide_background(slide, ESPRESSO)
    _add_ring(slide, Inches(-0.8), Inches(4.8), Inches(2.8), LATTE)
    _add_ring(slide, Inches(10.8), Inches(-0.8), Inches(2.7), LATTE)
    _add_text(
        slide,
        "EL ÚLTIMO SORBO",
        Inches(0.9),
        Inches(0.7),
        Inches(6.0),
        Inches(0.35),
        size=10,
        color=LATTE,
        bold=True,
    )
    _add_text(
        slide,
        "¡Gracias!",
        Inches(0.85),
        Inches(1.45),
        Inches(8.0),
        Inches(1.3),
        size=60,
        color=CREAM,
        bold=True,
        font=FONT_DISPLAY,
    )
    _add_text(
        slide,
        "“El café admite matices; la propina también.”",
        Inches(0.9),
        Inches(3.0),
        Inches(9.6),
        Inches(0.65),
        size=24,
        color=LATTE,
        italic=True,
        font=FONT_DISPLAY,
    )
    _add_text(
        slide,
        f"{rg.AUTHOR} · {rg.EMAIL}\n"
        f"{rg.SUBJECT} · {rg.PROFESSOR}\n"
        "TecNM Virtual · Maestría en Inteligencia Artificial",
        Inches(0.9),
        Inches(4.25),
        Inches(7.0),
        Inches(1.2),
        size=13,
        color=CREAM_DEEP,
        line_spacing=1.35,
    )
    _add_logos(slide, Inches(8.8), Inches(4.55), Inches(3.6), Inches(1.25))
    _add_text(
        slide,
        f"18 / 18 · Generado con {metrics['n']:,} tickets",
        Inches(2.15),
        Inches(6.55),
        Inches(7.0),
        Inches(0.3),
        size=9,
        color=LATTE,
    )


def _render_problem_pptx(slide, spec, metrics):
    """Construye la diapositiva del ejemplo 7.9 frente a 8.1."""
    _add_slide_title(slide, spec, 3)
    _add_card(
        slide,
        Inches(0.78),
        Inches(1.82),
        Inches(5.45),
        Inches(2.45),
        fill=LATTE_PALE,
        border=LATTE_SOFT,
        accent=LATTE,
    )
    _add_text(
        slide,
        "7.9",
        Inches(1.12),
        Inches(2.02),
        Inches(2.2),
        Inches(0.8),
        size=44,
        color=ESPRESSO,
        bold=True,
    )
    _add_text(
        slide,
        "Producto y servicio apenas por debajo del umbral.",
        Inches(1.15),
        Inches(2.92),
        Inches(4.6),
        Inches(0.65),
        size=13.5,
        color=ESPRESSO_SOFT,
    )
    _add_text(
        slide,
        "Propina baja · 5 %",
        Inches(1.15),
        Inches(3.62),
        Inches(4.4),
        Inches(0.35),
        size=13,
        color=LATTE,
        bold=True,
    )
    _add_card(
        slide,
        Inches(7.1),
        Inches(1.82),
        Inches(5.45),
        Inches(2.45),
        fill=MATCHA_PALE,
        border=RGBColor(0xC8, 0xE6, 0xC9),
        accent=MATCHA,
    )
    _add_text(
        slide,
        "8.1",
        Inches(7.44),
        Inches(2.02),
        Inches(2.2),
        Inches(0.8),
        size=44,
        color=ESPRESSO,
        bold=True,
    )
    _add_text(
        slide,
        "La misma experiencia, dos décimas por encima.",
        Inches(7.47),
        Inches(2.92),
        Inches(4.6),
        Inches(0.65),
        size=13.5,
        color=ESPRESSO_SOFT,
    )
    _add_text(
        slide,
        "Propina alta · 20 %",
        Inches(7.47),
        Inches(3.62),
        Inches(4.4),
        Inches(0.35),
        size=13,
        color=MATCHA_DARK,
        bold=True,
    )
    _add_text(
        slide,
        "Δ 0.2",
        Inches(6.31),
        Inches(2.54),
        Inches(0.74),
        Inches(0.4),
        size=15,
        color=ESPRESSO,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide,
        "La regla binaria convierte una diferencia mínima en un salto "
        "de 15 puntos porcentuales. La lógica difusa reemplaza ese salto "
        "por una transición gradual.",
        Inches(0.82),
        Inches(4.75),
        Inches(11.7),
        Inches(0.8),
        size=15,
        color=INK,
    )
    _add_text(
        slide,
        "Decisión: modelar grados de pertenencia en lugar de umbrales rígidos.",
        Inches(0.82),
        Inches(5.75),
        Inches(11.2),
        Inches(0.4),
        size=13,
        color=MATCHA_DARK,
        bold=True,
    )
    _add_footer(slide, 3)


def _render_content_pptx(slide, spec, index):
    """Construye una diapositiva de contenido genérica."""
    _add_slide_title(slide, spec, index)
    table = spec.get("table")
    image = spec.get("image")
    body = spec.get("body", [])

    if table is not None:
        if body:
            _add_text(
                slide,
                body[0],
                Inches(0.75),
                Inches(1.63),
                Inches(11.8),
                Inches(0.72),
                size=12.5,
                color=INK,
            )
        table_top = Inches(2.38) if body else Inches(1.68)
        table_height = Inches(spec.get("table_height", 4.35))
        _add_table(
            slide,
            table["columns"],
            table["rows"],
            Inches(0.72),
            table_top,
            Inches(11.9),
            table_height,
            font_size=spec.get("table_font", 9.5),
        )
        if len(body) > 1:
            _add_bullets(
                slide,
                body[1:],
                Inches(0.78),
                table_top + table_height + Inches(0.12),
                Inches(11.5),
                Inches(0.8),
                size=11.5,
                bullet_color=MATCHA,
                spacing=3,
            )
        _add_footer(slide, index)
        return

    if image is not None:
        stream = _fig_to_image_stream(image)
        _add_bullets(
            slide,
            body,
            Inches(0.78),
            Inches(1.75),
            Inches(4.85),
            Inches(4.85),
            size=spec.get("body_size", 14.5),
            bullet_color=LATTE,
            spacing=8,
        )
        _add_picture_fit(
            slide,
            stream,
            Inches(5.95),
            Inches(1.66),
            Inches(6.65),
            Inches(4.95),
        )
    else:
        _add_bullets(
            slide,
            body,
            Inches(0.82),
            Inches(1.78),
            Inches(11.6),
            Inches(4.75),
            size=spec.get("body_size", 17),
            bullet_color=LATTE,
            spacing=12,
        )
    if spec.get("note"):
        _add_text(
            slide,
            spec["note"],
            Inches(0.8),
            Inches(6.55),
            Inches(11.7),
            Inches(0.35),
            size=10.5,
            color=MUTED,
            italic=True,
        )
    _add_footer(slide, index)


# --------------------------------------------------------------------------- #
# Contenido compartido de las diapositivas
# --------------------------------------------------------------------------- #
def _build_slides(df) -> tuple[list[dict], dict]:
    """Prepara los datos y las 18 especificaciones de diapositiva."""
    prepared = rg._prepare_dataframe(df)
    metrics = rg._metrics(prepared)
    rules = rg._rules_dataframe()
    fcm_figure, clustered, fpc_value = fc.apply_fcm(
        prepared, n_clusters=3, m=2.0
    )
    if fcm_figure is None or clustered is None:
        raise ValueError(str(fpc_value))
    summary = fc.get_cluster_summary(clustered)
    fpc_figure = fc.plot_fpc_vs_clusters(prepared, max_clusters=6)

    rules_rows = [
        [row["Regla"], row["Producto"], row["Servicio"], row["Propina"]]
        for row in rules.to_dict(orient="records")
    ]
    cluster_rows = [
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
        for row in summary.to_dict(orient="records")
    ]

    slides = [
        {
            "layout": "cover",
            "title": "SisDifusos",
            "kicker": "Portada",
        },
        {
            "layout": "content",
            "title": "Agenda de la degustación",
            "kicker": "Menú del día",
            "body": [
                "01 · La propina binaria: 7.9 frente a 8.1",
                "02 · Principio de incompatibilidad de Zadeh",
                "03 · Funciones de membresía y operaciones",
                "04 · Matriz de relación y reglas IF-THEN",
                "05 · Mamdani frente a Max-Product",
                "06 · Mamdani frente a Sugeno",
                "07 · Superficie de decisión 3D",
                "08 · Fuzzy C-Means y coeficiente FPC",
                "09 · Por qué no usamos Tsukamoto",
                "10 · Conclusiones y recomendaciones",
            ],
            "body_size": 15.5,
        },
        {
            "layout": "problem",
            "title": "Problema: la propina binaria",
            "kicker": "El plato fuerte · U1",
        },
        {
            "layout": "content",
            "title": "El principio de Zadeh",
            "kicker": "Ingrediente base · U1",
            "body": [
                "A mayor complejidad del sistema, menor capacidad de hacer "
                "afirmaciones precisas y significativas.",
                "La propina depende de percepciones, expectativas, contexto "
                "y cultura; no de una frontera exacta.",
                "Un umbral en 8.0 convierte 7.9 y 8.1 en categorías opuestas.",
                "La alternativa difusa: grados de pertenencia y reglas "
                "lingüísticas en lugar de cortes rígidos.",
            ],
            "note": "Zadeh (1973): precisión y significado compiten en sistemas complejos.",
            "body_size": 16,
        },
        {
            "layout": "content",
            "title": "Funciones de membresía",
            "kicker": "Notas de cata · U2",
            "image": fl.plot_memberships(),
            "body": [
                "Producto y servicio: Mala/Malo, Regular, Excelente.",
                "Propina: Baja, Media, Alta en el universo 0-25 %.",
                "Funciones trapezoidales en los extremos y triangular en "
                "el centro.",
                "Las transiciones suaves son la base de la interpretabilidad.",
            ],
            "body_size": 13.5,
        },
        {
            "layout": "content",
            "title": "Operaciones entre conjuntos",
            "kicker": "Mezclas · U2",
            "image": fl.plot_set_operations("producto", "Mala", "Excelente"),
            "body": [
                "Unión: máximo de las membresías.",
                "Intersección: mínimo de las membresías.",
                "Complemento: 1 − μA(x).",
                "Estas operaciones sostienen la composición de reglas.",
            ],
            "body_size": 14,
        },
        {
            "layout": "content",
            "title": "Matriz de relación difusa",
            "kicker": "Maridaje · U3",
            "image": fl.plot_fuzzy_relation_heatmap(rule_index=4),
            "body": [
                "La regla R5 relaciona producto regular con servicio regular.",
                "Cada celda es min(μProducto(x), μServicio(y)).",
                "La zona central concentra la activación; las esquinas se "
                "desvanecen.",
                "La matriz describe el antecedente, todavía no la propina.",
            ],
            "body_size": 13.5,
        },
        {
            "layout": "content",
            "title": "Reglas IF-THEN",
            "kicker": "Receta · U3",
            "body": [
                "Nueve reglas cubren el producto cartesiano de las tres "
                "calidades del producto y las tres del servicio."
            ],
            "table": {
                "columns": ["Regla", "Producto", "Servicio", "Propina"],
                "rows": rules_rows,
            },
            "table_height": 4.55,
            "table_font": 10,
        },
        {
            "layout": "content",
            "title": "Mamdani vs Max-Product",
            "kicker": "Dos métodos · U3",
            "image": rg._create_agreement_figure(prepared),
            "body": [
                "Max-Min conserva la condición más débil.",
                "Max-Product atenúa la activación cuando ambas condiciones "
                "son moderadas.",
                "Las salidas son casi equivalentes en este dataset.",
                "Mamdani se mantiene como motor principal por su lectura "
                "directa.",
            ],
            "body_size": 13.5,
        },
        {
            "layout": "content",
            "title": "Mamdani vs Sugeno",
            "kicker": "Café solo o cortado · U4",
            "body": [
                "Ambos comparten reglas y antecedentes; cambian el "
                "consecuente y la desdifusificación."
            ],
            "table": {
                "columns": ["Criterio", "Mamdani", "Sugeno (TSK)"],
                "rows": [
                    ["Consecuente", "Conjunto difuso",
                     "Constante o lineal"],
                    ["Agregación", "Max-Min / Max-Product",
                     "Promedio ponderado"],
                    ["Desdifusificación", "Centroide",
                     "No requiere integración"],
                    ["Interpretabilidad", "Alta", "Media"],
                    ["Costo", "Mayor", "Menor"],
                    ["Uso aquí", "Motor principal", "Contraste"],
                ],
            },
            "table_height": 4.3,
            "table_font": 10.5,
        },
        {
            "layout": "content",
            "title": "Superficie de decisión 3D",
            "kicker": "Mapa de sabores · U4",
            "image": rg._create_surface_figure(),
            "body": [
                "La propina cambia de forma suave al recorrer producto y "
                "servicio.",
                "La pendiente se aplana en los extremos.",
                "No hay saltos: la interacción entre variables es continua.",
                "La superficie es la evidencia visual del razonamiento difuso.",
            ],
            "body_size": 13.5,
        },
        {
            "layout": "content",
            "title": "Fuzzy C-Means",
            "kicker": "Granos · U5",
            "image": fcm_figure,
            "body": [
                "Cada ticket pertenece a todos los clústeres con un grado.",
                "Variables: Calidad_Producto y Calidad_Servicio.",
                "c = 3 clústeres y m = 2.0.",
                "Las cruces marcan los centroides de cada grupo.",
            ],
            "body_size": 13.5,
        },
        {
            "layout": "content",
            "title": "Análisis de clústeres",
            "kicker": "Notas de cata · U5",
            "body": [
                f"FPC = {float(fpc_value):.3f}. Los promedios permiten "
                "traducir cada grupo a un perfil de experiencia."
            ],
            "table": {
                "columns": [
                    "Clúster",
                    "Tickets",
                    "Producto",
                    "Servicio",
                    "Propina Mamdani",
                ],
                "rows": cluster_rows,
            },
            "table_height": 3.1,
            "table_font": 11,
        },
        {
            "layout": "content",
            "title": "Coeficiente FPC",
            "kicker": "Punto de equilibrio · U5",
            "image": fpc_figure,
            "body": [
                "El FPC mide la nitidez de la partición.",
                "Cerca de 1: cada ticket tiene un clúster dominante.",
                "Cerca de 1/c: pertenencias muy compartidas.",
                "El punto latte marca el mayor FPC para c = 2 ... 6.",
            ],
            "body_size": 13.5,
        },
        {
            "layout": "content",
            "title": "Por qué no usamos Tsukamoto",
            "kicker": "Fuera del menú · Transparencia",
            "body": [
                "Tsukamoto requiere consecuentes monotónicos e invertibles.",
                "Nuestras etiquetas Baja, Media y Alta suben y bajan: no son "
                "monotónicas.",
                "La inversa de una trapezoidal no es única en su meseta.",
                "Forzar la monotonía destruiría la semántica de la propina.",
                "Decisión: explicar la limitación en lugar de deformar el "
                "modelo.",
            ],
            "note": "Transparencia académica: un modelo formalmente válido "
                    "también debe ser semánticamente correcto.",
            "body_size": 16,
        },
        {
            "layout": "content",
            "title": "Conclusiones",
            "kicker": "Para llevar",
            "body": [
                "La propina se modela como una salida gradual, no binaria.",
                f"Mamdani promedia {metrics['mamdani']:.2f} % y Sugeno "
                f"{metrics['sugeno']:.2f} % sobre {metrics['n']:,} tickets.",
                f"El error absoluto medio de Mamdani es "
                f"{metrics['mae_mamdani']:.2f} puntos porcentuales.",
                "Fuzzy C-Means aporta una lectura complementaria por "
                "perfiles de experiencia.",
            ],
            "body_size": 16,
        },
        {
            "layout": "content",
            "title": "Recomendaciones",
            "kicker": "Próxima tanda",
            "body": [
                "Validar con propinas observadas y no solo simuladas.",
                "Revisar las nueve reglas con el personal de la cafetería.",
                "Comparar funciones gaussianas sin perder interpretabilidad.",
                "Agregar contexto: turno, día, ticket promedio y tipo de "
                "producto.",
                "Automatizar la generación mensual de reportes y versionar "
                "los archivos.",
            ],
            "body_size": 15.5,
        },
        {
            "layout": "closing",
            "title": "¡Gracias!",
            "kicker": "El último sorbo",
        },
    ]
    if len(slides) != TOTAL_SLIDES:
        raise ValueError(
            f"Se esperaban {TOTAL_SLIDES} diapositivas y se construyeron "
            f"{len(slides)}."
        )
    return slides, metrics


def _close_slide_figures(slides: list[dict]) -> None:
    """Cierra las figuras que no hayan sido consumidas por una diapositiva."""
    for spec in slides:
        figure = spec.get("image")
        if figure is not None:
            try:
                plt.close(figure)
            except Exception:
                pass


def generate_presentation(df) -> bytes:
    """Genera la presentación de 18 diapositivas como bytes PPTX.

    Args:
        df: DataFrame con los tickets; se aceptan nombres de la app o de
            Supabase.

    Returns:
        bytes: Archivo PowerPoint listo para ``st.download_button``.
    """
    slides, metrics = _build_slides(df)
    presentation = Presentation()
    presentation.slide_width = SLIDE_W
    presentation.slide_height = SLIDE_H
    presentation.core_properties.title = "SisDifusos: El Arte de la Propina"
    presentation.core_properties.author = rg.AUTHOR
    presentation.core_properties.subject = rg.SUBJECT
    presentation.core_properties.last_modified_by = rg.AUTHOR
    presentation.core_properties.comments = f"Contacto: {rg.EMAIL}"

    try:
        for index, spec in enumerate(slides, start=1):
            slide = presentation.slides.add_slide(
                presentation.slide_layouts[6]
            )
            layout = spec.get("layout")
            if layout == "cover":
                _render_cover_pptx(slide, spec, metrics)
            elif layout == "closing":
                _render_closing_pptx(slide, spec, metrics)
            else:
                _set_slide_background(
                    slide, CREAM if index % 2 == 0 else WHITE
                )
                _add_ring(
                    slide,
                    Inches(11.75),
                    Inches(5.68),
                    Inches(1.1),
                    LATTE_SOFT,
                )
                accent = slide.shapes.add_shape(
                    MSO_SHAPE.RECTANGLE,
                    Inches(0),
                    Inches(0),
                    Inches(0.11),
                    SLIDE_H,
                )
                accent.fill.solid()
                accent.fill.fore_color.rgb = LATTE
                accent.line.fill.background()
                accent.shadow.inherit = False
                if layout == "problem":
                    _render_problem_pptx(slide, spec, metrics)
                else:
                    _render_content_pptx(slide, spec, index)
    finally:
        _close_slide_figures(slides)

    buffer = io.BytesIO()
    presentation.save(buffer)
    data = buffer.getvalue()
    if not data:
        raise ValueError("python-pptx devolvió una presentación vacía.")
    return data


# --------------------------------------------------------------------------- #
# Versión PDF de las diapositivas
# --------------------------------------------------------------------------- #
STAGE_W = 13.333 * inch
STAGE_H = 7.5 * inch


def _pdf_text(
    canvas,
    text,
    x,
    top,
    width,
    *,
    size=16,
    color=None,
    bold=False,
    italic=False,
    align=TA_LEFT,
    leading=None,
):
    """Dibuja texto con viñeta o párrafo usando coordenadas desde arriba."""
    color = color or rg.INK
    style = ParagraphStyle(
        "SlideText",
        fontName=rg.FONT_BOLD if bold else (rg.FONT_ITALIC if italic else rg.FONT),
        fontSize=size,
        leading=leading or size * 1.22,
        textColor=color,
        alignment=align,
        spaceAfter=0,
        spaceBefore=0,
    )
    paragraph = Paragraph(escape(str(text)).replace("\n", "<br/>"), style)
    _w, height = paragraph.wrap(width, 1000)
    paragraph.drawOn(canvas, x, STAGE_H - top - height)
    return height


def _pdf_bullets(
    canvas,
    items,
    x,
    top,
    width,
    *,
    size=14,
    color=None,
    gap=8,
    bullet_color=None,
    max_height=360,
):
    """Dibuja una lista de viñetas en la versión PDF de las diapositivas."""
    color = color or rg.INK
    bullet_color = bullet_color or rg.LATTE
    cursor = top
    for item in items:
        style = ParagraphStyle(
            "SlideBullet",
            fontName=rg.FONT,
            fontSize=size,
            leading=size * 1.24,
            textColor=color,
            leftIndent=14,
            firstLineIndent=-12,
            spaceAfter=0,
        )
        hex_color = bullet_color.hexval().replace("0x", "#")
        paragraph = Paragraph(
            f'<font color="{hex_color}">●</font>  ' + escape(str(item)),
            style,
        )
        _w, height = paragraph.wrap(width, 1000)
        if cursor + height > top + max_height:
            break
        paragraph.drawOn(canvas, x, STAGE_H - cursor - height)
        cursor += height + gap
    return cursor - top


def _pdf_picture(canvas, stream, left, top, max_width, max_height):
    """Dibuja una imagen PNG ajustada a una caja."""
    stream.seek(0)
    data = stream.getvalue()
    with PILImage.open(io.BytesIO(data)) as image:
        px_width, px_height = image.size
    draw_width, draw_height = _fit_size(
        px_width, px_height, max_width, max_height
    )
    x = left + (max_width - draw_width) / 2
    y = STAGE_H - top - max_height + (max_height - draw_height) / 2
    canvas.drawImage(
        ImageReader(io.BytesIO(data)),
        x,
        y,
        width=draw_width,
        height=draw_height,
        preserveAspectRatio=True,
        mask="auto",
    )


def _pdf_table(canvas, spec, left, top, max_width, max_height):
    """Dibuja una tabla del reporte en una página de diapositiva."""
    table_spec = spec["table"]
    columns = table_spec["columns"]
    rows = table_spec["rows"]
    count = len(columns)
    if count == 4:
        ratios = [0.15, 0.28, 0.28, 0.29]
    elif count == 5:
        ratios = [0.17, 0.17, 0.20, 0.20, 0.26]
    else:
        ratios = [1.0 / count] * count
    widths = [max_width * ratio for ratio in ratios]
    table = rg._styled_table(
        [columns, *rows],
        widths,
        center_columns=tuple(range(1, count)),
        font_size=spec.get("table_font", 9.5) - 0.7,
    )
    _w, height = table.wrapOn(canvas, max_width, max_height)
    if height > max_height:
        scale = max_height / height
        table = rg._styled_table(
            [columns, *rows],
            [width * scale for width in widths],
            center_columns=tuple(range(1, count)),
            font_size=max(6.2, (spec.get("table_font", 9.5) - 0.7) * scale),
        )
        _w, height = table.wrapOn(canvas, max_width, max_height)
    table.drawOn(canvas, left, STAGE_H - top - height)
    return height


def _pdf_ring(canvas, x, y, radius, color=None):
    """Dibuja un aro decorativo en la versión PDF."""
    canvas.setStrokeColor(color or rg.LATTE)
    canvas.setLineWidth(1.2)
    canvas.circle(x, y, radius, stroke=1, fill=0)


def _pdf_logos(canvas, left, top, width, height):
    """Dibuja la tarjeta blanca con los logotipos institucionales."""
    x = left
    y = STAGE_H - top - height
    canvas.setFillColor(rg.WHITE)
    canvas.setStrokeColor(rg.LATTE_SOFT)
    canvas.setLineWidth(0.8)
    canvas.roundRect(x, y, width, height, 10, stroke=1, fill=1)
    logos = [path for path in (LOGO_TECNM, LOGO_MAESTRIA) if os.path.isfile(path)]
    if not logos:
        return
    slot_width = width / (len(logos) + 1)
    for index, path in enumerate(logos, start=1):
        with PILImage.open(path) as image:
            px_width, px_height = image.size
        draw_width, draw_height = _fit_size(
            px_width, px_height, slot_width * 0.70, height * 0.70
        )
        logo_x = left + slot_width * index + (slot_width - draw_width) / 2
        logo_y = y + (height - draw_height) / 2
        canvas.drawImage(
            ImageReader(path),
            logo_x,
            logo_y,
            width=draw_width,
            height=draw_height,
            preserveAspectRatio=True,
            mask="auto",
        )


def _pdf_cover_logos(canvas, right, bottom, logo_width=1.2 * cm):
    """Dibuja los logos pequeños en la esquina inferior derecha del PDF."""
    logos = [path for path in (LOGO_TECNM, LOGO_MAESTRIA) if os.path.isfile(path)]
    if not logos:
        return

    card_width = 3.4 * cm
    card_height = 1.8 * cm
    left = right - card_width
    y = bottom
    canvas.setFillColor(rg.CREAM)
    canvas.setStrokeColor(rg.LATTE)
    canvas.setLineWidth(0.7)
    canvas.roundRect(left, y, card_width, card_height, 10, stroke=1, fill=1)

    sizes = []
    for path in logos:
        with PILImage.open(path) as image:
            px_width, px_height = image.size
        sizes.append(_fit_size(px_width, px_height, logo_width, 1.55 * cm))

    gap = 0.3 * cm
    total_width = sum(width for width, _ in sizes) + gap * (len(sizes) - 1)
    x = left + (card_width - total_width) / 2
    for path, (draw_width, draw_height) in zip(logos, sizes):
        logo_y = y + (card_height - draw_height) / 2
        canvas.drawImage(
            ImageReader(path),
            x,
            logo_y,
            width=draw_width,
            height=draw_height,
            preserveAspectRatio=True,
            mask="auto",
        )
        x += draw_width + gap


def _pdf_footer(canvas, index, dark=False):
    """Dibuja el pie de página de la presentación PDF."""
    color = rg.LATTE_SOFT if dark else rg.MUTED
    canvas.setStrokeColor(rg.LATTE if dark else rg.LATTE_SOFT)
    canvas.setLineWidth(0.5)
    canvas.line(50, 28, STAGE_W - 50, 28)
    canvas.setFillColor(color)
    canvas.setFont(rg.FONT, 7.2)
    canvas.drawString(50, 16, "SisDifusos · El Arte de la Propina")
    canvas.drawRightString(
        STAGE_W - 50, 16, f"Menú de conocimiento · {index:02d}"
    )


def _pdf_card(canvas, left, top, width, height, fill, stroke):
    """Dibuja una tarjeta redondeada en coordenadas desde arriba."""
    canvas.setFillColor(fill)
    canvas.setStrokeColor(stroke)
    canvas.setLineWidth(0.8)
    canvas.roundRect(
        left,
        STAGE_H - top - height,
        width,
        height,
        10,
        stroke=1,
        fill=1,
    )


def _pdf_slide_title(canvas, spec, index):
    """Dibuja kicker, título y numeración de una diapositiva PDF."""
    _pdf_text(
        canvas,
        spec["kicker"].upper(),
        52,
        18,
        780,
        size=9,
        color=rg.ESPRESSO_SOFT if index % 2 else rg.LATTE,
        bold=True,
    )
    _pdf_text(
        canvas,
        spec["title"],
        50,
        38,
        790,
        size=24,
        color=rg.ESPRESSO,
        bold=True,
    )
    canvas.setFillColor(rg.MATCHA)
    canvas.rect(52, STAGE_H - 79, 78, 3, stroke=0, fill=1)
    _pdf_text(
        canvas,
        f"{index:02d} / {TOTAL_SLIDES:02d}",
        840,
        28,
        70,
        size=8.5,
        color=rg.MUTED,
        bold=True,
        align=TA_RIGHT,
    )


def _pdf_cover(canvas, spec, metrics):
    """Construye la portada de la versión PDF."""
    canvas.setFillColor(rg.ESPRESSO)
    canvas.rect(0, 0, STAGE_W, STAGE_H, stroke=0, fill=1)
    _pdf_ring(canvas, STAGE_W - 86, 72, 72, rg.LATTE)
    _pdf_ring(canvas, STAGE_W - 58, 48, 38, rg.LATTE)
    _pdf_text(
        canvas,
        "SISDIFUSOS · MENÚ DE CONOCIMIENTO",
        60,
        38,
        STAGE_W - 120,
        size=10,
        color=rg.LATTE,
        bold=True,
        align=TA_CENTER,
    )
    _pdf_text(
        canvas,
        "☕ SisDifusos",
        60,
        92,
        STAGE_W - 120,
        size=44,
        color=rg.CREAM,
        bold=True,
        align=TA_CENTER,
    )
    _pdf_text(
        canvas,
        "El Arte de la Propina",
        60,
        170,
        STAGE_W - 120,
        size=26,
        color=rg.LATTE,
        italic=True,
        align=TA_CENTER,
    )
    _pdf_text(
        canvas,
        "Sistema difuso para estimar propinas a partir de la calidad "
        "del producto y del servicio en una cafetería.",
        150,
        220,
        STAGE_W - 300,
        size=14,
        color=rg.CREAM_DEEP,
        align=TA_CENTER,
    )
    _pdf_text(
        canvas,
        f"{rg.SUBJECT} · Unidades 1 a 5\n"
        f"Autor: {rg.AUTHOR} · {rg.EMAIL}\n"
        f"Docente: {rg.PROFESSOR}\n"
        f"{metrics['n']:,} tickets analizados",
        130,
        312,
        STAGE_W - 260,
        size=11,
        color=rg.CREAM_DEEP,
        leading=17,
        align=TA_CENTER,
    )
    _pdf_text(
        canvas,
        "01 / 18",
        840,
        35,
        70,
        size=9,
        color=rg.LATTE,
        bold=True,
        align=TA_RIGHT,
    )
    _pdf_cover_logos(canvas, STAGE_W - 40, 36)
    canvas.setFillColor(rg.MATCHA)
    canvas.rect((STAGE_W - 120) / 2, 55, 120, 3, stroke=0, fill=1)


def _pdf_closing(canvas, spec, metrics):
    """Construye la diapositiva de cierre en PDF."""
    canvas.setFillColor(rg.ESPRESSO)
    canvas.rect(0, 0, STAGE_W, STAGE_H, stroke=0, fill=1)
    _pdf_ring(canvas, 55, 70, 70, rg.LATTE)
    _pdf_ring(canvas, STAGE_W - 62, STAGE_H - 55, 58, rg.LATTE)
    _pdf_text(
        canvas,
        "EL ÚLTIMO SORBO",
        52,
        40,
        500,
        size=10,
        color=rg.LATTE,
        bold=True,
    )
    _pdf_text(
        canvas,
        "¡Gracias!",
        50,
        95,
        650,
        size=48,
        color=rg.CREAM,
        bold=True,
    )
    _pdf_text(
        canvas,
        "“El café admite matices; la propina también.”",
        54,
        205,
        700,
        size=20,
        color=rg.LATTE,
        italic=True,
    )
    _pdf_text(
        canvas,
        f"{rg.AUTHOR} · {rg.EMAIL}\n"
        f"{rg.SUBJECT} · {rg.PROFESSOR}\n"
        "TecNM Virtual · Maestría en Inteligencia Artificial",
        54,
        310,
        520,
        size=12,
        color=rg.CREAM_DEEP,
        leading=18,
    )
    _pdf_logos(canvas, 650, 315, 260, 92)
    _pdf_text(
        canvas,
        f"18 / 18 · Generado con {metrics['n']:,} tickets",
        175,
        470,
        500,
        size=9,
        color=rg.LATTE,
    )


def _pdf_problem(canvas, spec, metrics):
    """Construye la diapositiva del problema en la versión PDF."""
    _pdf_slide_title(canvas, spec, 3)
    _pdf_card(canvas, 52, 128, 400, 175, rg.LATTE_PALE, rg.LATTE_SOFT)
    _pdf_text(canvas, "7.9", 80, 143, 150, size=36, color=rg.ESPRESSO,
              bold=True)
    _pdf_text(
        canvas,
        "Producto y servicio apenas por debajo del umbral.",
        82,
        205,
        330,
        size=12,
        color=rg.ESPRESSO_SOFT,
    )
    _pdf_text(canvas, "Propina baja · 5 %", 82, 257, 300, size=12,
              color=rg.LATTE, bold=True)

    _pdf_card(canvas, 508, 128, 400, 175, rg.colors.HexColor("#E8F5E9"),
              rg.colors.HexColor("#C8E6C9"))
    _pdf_text(canvas, "8.1", 536, 143, 150, size=36, color=rg.ESPRESSO,
              bold=True)
    _pdf_text(
        canvas,
        "La misma experiencia, dos décimas por encima.",
        538,
        205,
        330,
        size=12,
        color=rg.ESPRESSO_SOFT,
    )
    _pdf_text(canvas, "Propina alta · 20 %", 538, 257, 300, size=12,
              color=rg.MATCHA_DARK, bold=True)
    _pdf_text(canvas, "Δ 0.2", 448, 190, 64, size=13, color=rg.ESPRESSO,
              bold=True, align=TA_CENTER)
    _pdf_text(
        canvas,
        "La regla binaria convierte una diferencia mínima en un salto "
        "de 15 puntos porcentuales. La lógica difusa reemplaza ese salto "
        "por una transición gradual.",
        55,
        340,
        840,
        size=13.5,
        color=rg.INK,
    )
    _pdf_text(
        canvas,
        "Decisión: modelar grados de pertenencia en lugar de umbrales rígidos.",
        55,
        415,
        820,
        size=12,
        color=rg.MATCHA_DARK,
        bold=True,
    )
    _pdf_footer(canvas, 3)


def _pdf_content(canvas, spec, index):
    """Construye una diapositiva de contenido en la versión PDF."""
    _pdf_slide_title(canvas, spec, index)
    table = spec.get("table")
    image = spec.get("image")
    body = spec.get("body", [])

    if table is not None:
        if body:
            _pdf_text(canvas, body[0], 52, 95, 840, size=11,
                      color=rg.INK)
        _pdf_table(canvas, spec, 52, 145, 850, 305)
        _pdf_footer(canvas, index)
        return

    if image is not None:
        stream = _fig_to_image_stream(image)
        _pdf_bullets(
            canvas,
            body,
            52,
            120,
            345,
            size=spec.get("body_size", 14.5) - 1,
            gap=8,
            bullet_color=rg.LATTE,
            max_height=330,
        )
        _pdf_picture(canvas, stream, 415, 92, 490, 380)
    else:
        _pdf_bullets(
            canvas,
            body,
            54,
            118,
            840,
            size=spec.get("body_size", 17) - 1.5,
            gap=12,
            bullet_color=rg.LATTE,
            max_height=335,
        )
    if spec.get("note"):
        _pdf_text(
            canvas,
            spec["note"],
            54,
            486,
            840,
            size=9.5,
            color=rg.MUTED,
            italic=True,
        )
    _pdf_footer(canvas, index)


def _render_slide_pdf(canvas, spec, index, metrics):
    """Renderiza una especificación de diapositiva en el PDF."""
    layout = spec.get("layout")
    if layout == "cover":
        _pdf_cover(canvas, spec, metrics)
        return
    if layout == "closing":
        _pdf_closing(canvas, spec, metrics)
        return

    canvas.setFillColor(rg.CREAM if index % 2 == 0 else rg.WHITE)
    canvas.rect(0, 0, STAGE_W, STAGE_H, stroke=0, fill=1)
    canvas.setFillColor(rg.LATTE)
    canvas.rect(0, 0, 8, STAGE_H, stroke=0, fill=1)
    _pdf_ring(canvas, STAGE_W - 38, 44, 40, rg.LATTE_SOFT)
    if layout == "problem":
        _pdf_problem(canvas, spec, metrics)
    else:
        _pdf_content(canvas, spec, index)


def generate_presentation_pdf(df) -> bytes:
    """Genera una versión PDF de las 18 diapositivas.

    La composición replica el contenido, los fondos alternados y las
    gráficas de la presentación PPTX, sin depender de LibreOffice.
    """
    slides, metrics = _build_slides(df)
    buffer = io.BytesIO()
    pdf = pdf_canvas.Canvas(
        buffer,
        pagesize=(STAGE_W, STAGE_H),
        pageCompression=1,
    )
    try:
        for index, spec in enumerate(slides, start=1):
            _render_slide_pdf(pdf, spec, index, metrics)
            pdf.showPage()
        pdf.save()
    finally:
        _close_slide_figures(slides)
    data = buffer.getvalue()
    if not data:
        raise ValueError("ReportLab devolvió una presentación PDF vacía.")
    return data

