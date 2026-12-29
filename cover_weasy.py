"""
cover_weasy.py -- build the full-wrap cover as HTML and print it with WeasyPrint.

The cover is one wide page: 3 mm bleed, the back cover, the spine, the front
cover, 3 mm bleed. Every element is an absolutely positioned box measured in
millimetres from the top-left corner of that page, which is exactly how a
cover is specified to a press.

Spine text is rotated with a CSS transform, so it reads down the spine the way
Indian and British presses expect. Colours are device-cmyk(), so no conversion
happens anywhere.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import Callable, Optional

import calculations as calc
import colors as col
import fonts
import image_ops
import project as proj


def _mm(value: float) -> str:
    return f"{value:.2f}mm"


def _cmyk(color) -> str:
    c, m, y, k = col.as_cmyk(color)
    return f"device-cmyk({c / 100:.4f} {m / 100:.4f} {y / 100:.4f} {k / 100:.4f})"


def _font_url(path: Optional[Path]) -> str:
    return path.resolve().as_uri() if path else ""


def _fonts_css(project) -> str:
    """The cover's own font, and any face chosen for one element.

    Behind every one of them sits a Devanagari and a Latin face, so a cover
    title with an English word in it still sets whole.
    """
    key = getattr(project.cover, "font_family", fonts.DEFAULT_COVER)
    parts = [fonts.stack_css(key, "Cover")]
    for element in project.cover.elements:
        chosen = getattr(element, "font_key", "")
        if chosen and chosen != key:
            parts.append(fonts.stack_css(chosen, _element_prefix(element)))
    return "\n".join(parts)


def _element_prefix(element) -> str:
    """A CSS family name for one element's own face."""
    return "Elem" + "".join(ch for ch in (element.label or element.kind)
                            if ch.isalnum())[:12] or "Elem"


def _element_html(element: proj.CoverElement, geometry: calc.CoverGeometry,
                  page_colour: Optional[dict] = None) -> str:
    if not element.visible:
        return ""
    left = element.abs_x_mm(geometry)
    style = [
        f"left: {_mm(left)}",
        f"top: {_mm(element.y_mm)}",
        f"width: {_mm(element.w_mm)}",
        f"height: {_mm(element.h_mm)}",
    ]
    if element.kind == "panel":
        style.append(f"background: {_cmyk(element.color)}")
        return f'<div class="panel" style="{"; ".join(style)}"></div>'
    if element.kind == "shape":
        style.append(f"background: {_cmyk(element.color)}")
        if element.shape == "ellipse":
            style.append("border-radius: 50%")
        if element.shape == "line":
            style.append(f"height: {_mm(max(0.1, element.line_width_mm))}")
        return f'<div class="panel" style="{"; ".join(style)}"></div>'
    if element.kind == "image":
        # The picture is prepared as a print-ready CMYK JPEG first, so what goes
        # into the PDF is exactly what the press gets, with no RGB anywhere.
        path = image_ops.processed_path(element, page_colour)
        if path is not None:
            # The picture goes in as the image itself, with no box around it.
            # A wrapper box is drawn by the PDF as its own group, and a group
            # changes the colour of every pixel in it by a level or two, which
            # leaves a faint rectangle where the picture's ground is meant to
            # be the same ink as the page. Without the box the picture's ink is
            # the page's ink, exactly, so a faded edge leaves no seam at all.
            style.insert(0, "position: absolute")
            style.append("object-fit: fill")
            return (f'<img class="picture-img" src="{path.resolve().as_uri()}" '
                    f'style="{"; ".join(style)}">')
        return (f'<div class="picture" style="{"; ".join(style)}">'
                "PICTURE GOES HERE</div>")
    if not element.text.strip():
        return ""
    style.append(f"color: {_cmyk(element.color)}")
    chosen = getattr(element, "font_key", "")
    if chosen:
        # Single quotes: this goes inside a double quoted style attribute, and
        # a double quote in the family name would end the attribute early and
        # throw away every style after it.
        family = fonts.stack(chosen, _element_prefix(element)).replace('"', "'")
        style.append(f"font-family: {family}")
    style.append(f"font-size: {element.font_pt:g}pt")
    style.append("font-weight: bold" if element.bold else "font-weight: normal")
    style.append({
        "left": "text-align: left",
        "right": "text-align: right",
    }.get(element.align, "text-align: center"))
    style.append("align-items: " + {"top": "flex-start", "bottom": "flex-end"}
                 .get(element.valign, "center"))
    style.append(f"letter-spacing: {element.letter_spacing_pt:g}pt")
    style.append(
        f"line-height: {max(50.0, element.line_spacing_pct) / 100.0:.2f}")
    return _text_with_effects(element, style)


def _copy_of_text(element, style: list[str], colour, dx_mm: float,
                  dy_mm: float) -> str:
    """One offset copy of the text: a shadow, or a piece of an outline.

    WeasyPrint has no text-shadow and no text stroke, so an outline is drawn
    the way a letterpress printer would have understood it: the same words in
    the outline colour, nudged around the real ones, with the real words on
    top.
    """
    moved = list(style)
    moved[0] = f"left: calc({style[0].split(': ', 1)[1]} + {_mm(dx_mm)})"
    moved[1] = f"top: calc({style[1].split(': ', 1)[1]} + {_mm(dy_mm)})"
    moved.append(f"color: {_cmyk(colour)}")
    return (f'<div class="text" style="{"; ".join(moved)}">'
            f'<div class="inner">{html.escape(element.text)}</div></div>')


def _text_with_effects(element, style: list[str]) -> str:
    parts = []
    width = max(0.0, float(element.outline_width_mm))
    if element.outline_color and width > 0:
        for dx, dy in ((-width, 0), (width, 0), (0, -width), (0, width),
                       (-width, -width), (width, -width),
                       (-width, width), (width, width)):
            parts.append(_copy_of_text(element, style, element.outline_color,
                                       dx, dy))
    if element.shadow_color and (element.shadow_x_mm or element.shadow_y_mm):
        parts.append(_copy_of_text(element, style, element.shadow_color,
                                   element.shadow_x_mm, element.shadow_y_mm))
    parts.append(f'<div class="text" style="{"; ".join(style)}">'
                 f'<div class="inner">{html.escape(element.text)}</div></div>')
    return "".join(parts)


def _strokes_html(project: proj.Project,
                  geometry: calc.CoverGeometry) -> str:
    """The freehand brush strokes, drawn on top of everything else.

    Each stroke becomes a run of round dots of the brush's own width, spaced
    closely enough along the line that they touch. That keeps the drawing inside
    the same CMYK path as the rest of the cover: WeasyPrint has no SVG colour
    that survives as ink percentages, but a solid div with a device-cmyk
    background does, and the PDF check counts them.

    An eraser stroke is drawn in the cover's background colour, which is how a
    printer would understand erasing: it paints the paper colour back on.
    """
    cover = project.cover
    strokes = getattr(cover, "strokes", None) or []
    if not strokes:
        return ""
    parts = []
    for stroke in strokes:
        points = stroke.get("points") or []
        if not points:
            continue
        width = max(0.2, float(stroke.get("width_mm", 1.0)))
        colour = (cover.background if stroke.get("erase")
                  else (stroke.get("colour") or col.make_color("Black")))
        step = max(0.4, width * 0.35)
        dots = [(float(points[0][0]), float(points[0][1]))]
        for index in range(1, len(points)):
            x0, y0 = float(points[index - 1][0]), float(points[index - 1][1])
            x1, y1 = float(points[index][0]), float(points[index][1])
            count = int(max(abs(x1 - x0), abs(y1 - y0)) / step) + 1
            for step_index in range(1, count + 1):
                ratio = step_index / count
                dots.append((x0 + (x1 - x0) * ratio, y0 + (y1 - y0) * ratio))
        for x, y in dots:
            parts.append(
                f'<div class="dot" style="left: {_mm(x - width / 2)}; '
                f'top: {_mm(y - width / 2)}; width: {_mm(width)}; '
                f'height: {_mm(width)}; background: {_cmyk(colour)};"></div>')
    return "".join(parts)


def _spine_html(project: proj.Project, geometry: calc.CoverGeometry) -> str:
    cover = project.cover
    if cover.spine_mode == "none" or geometry.spine_mm <= 0:
        return ""
    # Below this width the text cannot sit on the spine without spilling onto
    # the covers, so nothing is drawn there at all. The app says why instead.
    if geometry.spine_mm < calc.MIN_SPINE_FOR_TEXT_MM:
        return ""
    if cover.spine_mode == "custom":
        title = cover.spine_title.strip()
        author = cover.spine_author.strip()
    else:
        title = project.details.title.strip()
        author = project.details.author.strip()
    text = "   ".join(part for part in (title, author) if part)
    if not text:
        return ""
    angle = 90 if cover.spine_direction == "top-to-bottom" else -90
    return (
        f'<div class="spine" style="left: {_mm(geometry.spine_x)}; '
        f'top: {_mm(geometry.top_y)}; width: {_mm(geometry.spine_mm)}; '
        f'height: {_mm(geometry.trim_h)};">'
        f'<div class="spine-text" style="transform: rotate({angle}deg); '
        f'color: {_cmyk(cover.spine_color)}; '
        f'font-size: {cover.spine_font_pt:g}pt;">{html.escape(text)}</div></div>')


def _barcode_html(project: proj.Project, geometry: calc.CoverGeometry) -> str:
    cover = project.cover
    if not cover.show_barcode:
        return ""
    width = 38.0
    height = width * 0.55
    left = cover.barcode_x_mm if cover.barcode_x_mm > 0 else geometry.back_x + 12
    top = (cover.barcode_y_mm if cover.barcode_y_mm > 0
           else geometry.top_y + geometry.trim_h - height - 15)
    isbn = project.details.isbn.strip() or "add the ISBN here"
    return (
        f'<div class="barcode" style="left: {_mm(left)}; top: {_mm(top)}; '
        f'width: {_mm(width)}; height: {_mm(height)};">'
        "<div>BARCODE PLACEHOLDER</div>"
        f"<div>{html.escape(isbn)}</div>"
        "<div>replace before printing</div></div>")


def build_cover_html(project: proj.Project) -> str:
    geometry = project.geometry()
    page_colour = project.cover.background
    body = "".join(_element_html(element, geometry, page_colour)
                   for element in project.cover.elements)
    body += _strokes_html(project, geometry)
    # The page is the trim size, and the bleed is declared to the PDF: that
    # grows the media box past the trim and records the trim box, so a printer
    # is told where the book is cut. The body is then shifted out by the bleed,
    # so every element keeps its place in the bleed-wide coordinate system the
    # app works in, and the background runs to the edge of the bleed.
    bleed = geometry.bleed_mm
    trim_w = geometry.total_w - 2 * bleed
    trim_h = geometry.total_h - 2 * bleed
    css = f"""
{_fonts_css(project)}
@page {{ size: {_mm(trim_w)} {_mm(trim_h)}; margin: 0; bleed: {_mm(bleed)};
        background: {_cmyk(project.cover.background)}; }}
html, body {{ margin: 0; padding: 0; }}
body {{ position: relative; left: {_mm(-bleed)}; top: {_mm(-bleed)};
        width: {_mm(geometry.total_w)};
        height: {_mm(geometry.total_h)};
        font-family: {fonts.stack(getattr(project.cover, "font_family", fonts.DEFAULT_COVER), "Cover")};
        background: {_cmyk(project.cover.background)}; }}
.panel {{ position: absolute; }}
.picture-img {{ display: block; }}
.picture {{ position: absolute; background: {_cmyk(col.make_color("Light Grey"))};
            color: {_cmyk(col.make_color("Dark Grey"))}; font-size: 9pt;
            display: flex; align-items: center; justify-content: center;
            text-align: center; }}
.text {{ position: absolute; display: flex; justify-content: center;
         line-height: 1.25; }}
.text .inner {{ width: 100%; }}
.dot {{ position: absolute; border-radius: 50%; }}
.spine {{ position: absolute; display: flex; align-items: center;
          justify-content: center; }}
.spine-text {{ white-space: nowrap; font-family: "BookSans";
               font-weight: bold; }}
.barcode {{ position: absolute; border: 0.3mm solid {_cmyk(col.make_color("Black"))};
            background: {_cmyk(col.make_color("White"))};
            color: {_cmyk(col.make_color("Black"))}; font-family: "BookSans";
            font-size: 6.5pt; text-align: center;
            display: flex; flex-direction: column; justify-content: center; }}
"""
    return ('<!doctype html><html lang="mr"><head><meta charset="utf-8">'
            f"<title>{html.escape(project.book_title())} - cover</title>"
            f"<style>{css}</style></head><body>{body}"
            f"{_spine_html(project, geometry)}{_barcode_html(project, geometry)}"
            "</body></html>")


def build_guides_html(project: proj.Project) -> str:
    """A second copy for checking: trim lines and the two spine folds."""
    geometry = project.geometry()
    ink = _cmyk(col.make_color("Rich Black"))
    css = f"""
@page {{ size: {_mm(geometry.total_w)} {_mm(geometry.total_h)}; margin: 0; }}
html, body {{ margin: 0; padding: 0; }}
body {{ position: relative; width: {_mm(geometry.total_w)};
        height: {_mm(geometry.total_h)}; background: white;
        font-family: "BookSans"; font-size: 7pt; color: {ink}; }}
.guide {{ position: absolute; border: 0.2mm dashed {ink}; }}
.vline {{ position: absolute; border-left: 0.2mm dashed {ink}; }}
.label {{ position: absolute; }}
"""
    trim = (f'<div class="guide" style="left: {_mm(geometry.bleed_mm)}; '
            f'top: {_mm(geometry.bleed_mm)}; '
            f'width: {_mm(geometry.trim_w * 2 + geometry.spine_mm)}; '
            f'height: {_mm(geometry.trim_h)};"></div>')
    folds = (
        f'<div class="vline" style="left: {_mm(geometry.spine_x)}; top: 0; '
        f'height: {_mm(geometry.total_h)};"></div>'
        f'<div class="vline" style="left: {_mm(geometry.front_x)}; top: 0; '
        f'height: {_mm(geometry.total_h)};"></div>')
    labels = (
        f'<div class="label" style="left: {_mm(geometry.back_x + 2)}; '
        f'top: {_mm(geometry.bleed_mm + 4)};">BACK COVER</div>'
        f'<div class="label" style="left: {_mm(geometry.spine_x + 1)}; '
        f'top: {_mm(geometry.total_h - 6)};">SPINE</div>'
        f'<div class="label" style="left: {_mm(geometry.front_x + 2)}; '
        f'top: {_mm(geometry.bleed_mm + 4)};">FRONT COVER</div>')
    return ('<!doctype html><html lang="mr"><head><meta charset="utf-8">'
            f"<title>cover guides</title><style>{css}</style></head>"
            f"<body>{trim}{folds}{labels}</body></html>")


def render(project: proj.Project, out_path: str | Path,
           guides_path: Optional[str | Path] = None,
           report: Optional[Callable[[str], None]] = None) -> dict:
    """Write the cover PDF, and the guides copy when asked."""
    from weasyprint import HTML

    report = report or (lambda message: None)
    geometry = project.geometry()
    report(f"Drawing a {geometry.total_w:.1f} by {geometry.total_h:.1f} mm wrap")
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=build_cover_html(project)).write_pdf(str(out_path))

    guides = None
    if guides_path and project.cover.export_guides:
        guides = Path(guides_path)
        guides.parent.mkdir(parents=True, exist_ok=True)
        HTML(string=build_guides_html(project)).write_pdf(str(guides))
    return {
        "width_mm": geometry.total_w,
        "height_mm": geometry.total_h,
        "spine_mm": geometry.spine_mm,
        "guides_path": guides,
    }
