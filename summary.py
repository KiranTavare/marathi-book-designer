"""
summary.py -- the spoken/written description of the cover.

This is what Alt+R, Read cover summary, produces: a structured account of the
whole wrap, in words, so a blind designer can check a cover without seeing it.
It reports the trim size, the spine and where it came from, the three zones,
the background, every element with its position, size, colour and alignment,
the spine text, the barcode placeholder, contrast against what is behind each
piece of text, and whether anything sits in the bleed where the guillotine
will cut it off.
"""

from __future__ import annotations

import calculations as calc
import colors as col
import image_ops
import project as proj


def _mm(value: float) -> str:
    return f"{value:.1f} mm"


def _pt(value: float) -> str:
    return f"{value:g} pt"


def _align_words(element: proj.CoverElement) -> str:
    horizontal = {"left": "left aligned", "right": "right aligned"}.get(
        element.align, "centred")
    vertical = {"top": "at the top", "bottom": "at the bottom"}.get(
        element.valign, "centred vertically")
    return f"{horizontal}, {vertical}"


def _background_for(element: proj.CoverElement,
                    project: proj.Project) -> dict:
    """The colour that ends up behind a piece of text: the topmost panel that
    covers it, otherwise the cover background."""
    geometry = project.geometry()
    centre_x = element.abs_x_mm(geometry) + element.w_mm / 2.0
    centre_y = element.y_mm + element.h_mm / 2.0
    colour = project.cover.background
    for candidate in project.cover.elements:
        if candidate is element or candidate.kind != "panel":
            continue
        if not candidate.visible:
            continue
        left = candidate.abs_x_mm(geometry)
        if (left <= centre_x <= left + candidate.w_mm
                and candidate.y_mm <= centre_y <= candidate.y_mm + candidate.h_mm):
            colour = candidate.color
    return colour


def spine_report(project: proj.Project) -> str:
    geometry = project.geometry()
    cover = project.cover
    lines = []
    if cover.spine_mode == "none":
        lines.append("Spine: left blank by choice.")
        return "\n".join(lines)
    if cover.spine_mode == "custom":
        title = cover.spine_title.strip()
        author = cover.spine_author.strip()
    else:
        title = project.details.title.strip()
        author = project.details.author.strip()
    text = "   ".join(part for part in (title, author) if part)
    if not text:
        lines.append("Spine: no text, because the title and author are empty.")
        return "\n".join(lines)
    if geometry.spine_mm < calc.MIN_SPINE_FOR_TEXT_MM:
        lines.append(
            f"Spine: {geometry.spine_mm:.1f} mm is too thin for text, so the "
            f"title was left off. Text needs a spine of at least "
            f"{calc.MIN_SPINE_FOR_TEXT_MM:.0f} mm.")
        return "\n".join(lines)
    check = calc.spine_text_check(geometry.spine_mm, geometry.trim_h,
                                  cover.spine_font_pt, text)
    direction = ("reads from the top of the spine down"
                 if cover.spine_direction == "top-to-bottom"
                 else "reads from the bottom of the spine up")
    lines.append(
        f'Spine text: "{text}", {_pt(cover.spine_font_pt)}, '
        f"{col.describe(cover.spine_color)}, rotated 90 degrees so it "
        f"{direction}.")
    lines.append(f"Spine check: {check['message']}")
    return "\n".join(lines)


def cover_summary(project: proj.Project) -> str:
    """The whole cover, in words."""
    geometry = project.geometry()
    details = project.details
    cover = project.cover
    interior = project.interior
    trim_w, trim_h = project.trim_mm()
    out: list[str] = []

    out.append("COVER SUMMARY")
    out.append(f"Book: {project.book_title()}"
               + (f" by {details.author.strip()}" if details.author.strip() else ""))
    out.append("")
    out.append("SIZE AND PAPER")
    out.append(f"Trim size: {interior.trim_name}, {_mm(trim_w)} by {_mm(trim_h)}.")
    out.append(f"Pages: {project.measured_pages}." if project.measured_pages
               else "Pages: not counted yet, so the spine cannot be calculated.")
    out.append(f"Paper: {interior.paper_name}, {interior.gsm} gsm, "
               f"bulk factor {interior.paper().bulk:g}.")
    out.append(f"Spine: {_mm(geometry.spine_mm)}, "
               f"{project.spine_source()}.")
    out.append(f"Wrap: {_mm(geometry.total_w)} wide by {_mm(geometry.total_h)} "
               f"high, including {_mm(geometry.bleed_mm)} bleed on every side.")
    out.append(f"Zones: back cover {_mm(geometry.back_x)} to "
               f"{_mm(geometry.spine_x)}; spine {_mm(geometry.spine_x)} to "
               f"{_mm(geometry.front_x)}; front cover "
               f"{_mm(geometry.front_x)} to "
               f"{_mm(geometry.front_x + geometry.trim_w)}.")
    out.append("")
    out.append("BACKGROUND")
    out.append(f"Whole cover: {col.describe(cover.background)}.")
    out.append("")

    out.append("FRONT COVER")
    front = [e for e in cover.elements
             if e.visible and e.anchor == "front" and e.kind != "image"]
    images = [e for e in cover.elements if e.visible and e.kind == "image"]
    described = [element for element in images if element.image_path.strip()]
    if described:
        for element in described:
            out.append(image_ops.describe(element))
    elif cover.front_image_path.strip():
        out.append(f"Picture: {cover.front_image_path}.")
    elif images:
        out.append("Picture: none chosen yet, a grey placeholder box is drawn.")
    if not front and not images:
        out.append("Nothing placed on the front cover yet.")
    for element in front:
        out.append(_element_line(element, project))
    out.append("")

    out.append("BACK COVER")
    back = [e for e in cover.elements
            if e.visible and e.anchor == "back" and e.kind != "image"]
    if not back:
        out.append("Nothing placed on the back cover yet.")
    for element in back:
        out.append(_element_line(element, project))
    if cover.show_barcode:
        width = max(30.0, 38.0)
        height = width * 0.55
        x = cover.barcode_x_mm if cover.barcode_x_mm > 0 else geometry.back_x + 12
        y = (cover.barcode_y_mm if cover.barcode_y_mm > 0
             else geometry.top_y + geometry.trim_h - height - 15)
        out.append(
            f"Barcode: a placeholder box {_mm(width)} by {_mm(height)} at "
            f"{_mm(x)} from the left and {_mm(y)} from the top. It is not a "
            "real barcode yet.")
    else:
        out.append("Barcode: switched off.")
    out.append("")

    out.append("SPINE")
    out.append(spine_report(project))
    out.append("")

    out.append("CHECKS")
    out.extend(_checks(project))
    return "\n".join(out)


def _element_line(element: proj.CoverElement,
                  project: proj.Project) -> str:
    geometry = project.geometry()
    x = element.abs_x_mm(geometry)
    if element.kind == "text":
        kind = "Text"
    elif element.kind == "shape":
        kind = {"ellipse": "Ellipse", "line": "Line"}.get(
            element.shape, "Rectangle")
    else:
        kind = "Panel"
    elements = project.cover.elements
    try:
        place = elements.index(element) + 1
        layer = f"layer {place} of {len(elements)}"
    except ValueError:
        layer = "layer unknown"
    if element.kind == "text":
        words = element.text.strip().replace("\n", " ")
        if len(words) > 60:
            words = words[:60] + "..."
        body = f'{kind} "{element.label or "untitled"}": "{words}"'
    else:
        body = f'{kind} "{element.label or "untitled"}"'
    parts = [
        body,
        layer,
        f"{_mm(element.w_mm)} wide by {_mm(element.h_mm)} high",
        f"left edge {_mm(x)}",
        f"top {_mm(element.y_mm)}",
    ]
    if element.kind == "text":
        parts.append(_pt(element.font_pt))
        parts.append("bold" if element.bold else "regular")
        parts.append(_align_words(element))
    parts.append(col.describe(element.color))
    if element.kind == "text":
        if element.letter_spacing_pt:
            parts.append(f"letter spacing {element.letter_spacing_pt:g} points")
        if element.line_spacing_pct and element.line_spacing_pct != 125:
            parts.append(f"line spacing {element.line_spacing_pct:g} per cent")
        if element.outline_color and element.outline_width_mm:
            parts.append(
                f"outlined in {col.name_of(element.outline_color)} by "
                f"{element.outline_width_mm:g} millimetres")
        if element.shadow_color and (element.shadow_x_mm or element.shadow_y_mm):
            parts.append(
                f"shadow in {col.name_of(element.shadow_color)}, "
                f"{element.shadow_x_mm:g} across and {element.shadow_y_mm:g} down")
    if element.kind == "shape" and element.shape == "line":
        parts.append(f"{element.line_width_mm:g} millimetres thick")
    line = ", ".join(parts)
    if element.kind == "text":
        behind = _background_for(element, project)
        reading = col.readability(element.color, behind)
        line += (f". Contrast against {col.name_of(behind)}: "
                 f"{reading['ratio']}:1, {reading['grade'].lower()}")
        if reading["notes"]:
            line += ". " + " ".join(reading["notes"])
    return line


def _checks(project: proj.Project) -> list[str]:
    geometry = project.geometry()
    cover = project.cover
    out: list[str] = []
    bleed = geometry.bleed_mm

    thin = geometry.spine_mm < calc.MIN_SPINE_FOR_TEXT_MM
    if thin:
        out.append(
            f"Spine width: {_mm(geometry.spine_mm)} is under the "
            f"{_mm(calc.MIN_SPINE_FOR_TEXT_MM)} minimum, so spine text will "
            "not print cleanly.")
    else:
        out.append(f"Spine width: {_mm(geometry.spine_mm)} is thick enough "
                   "for spine text.")

    outside = []
    for element in cover.elements:
        if not element.visible:
            continue
        left = element.abs_x_mm(geometry)
        right = left + element.w_mm
        bottom = element.y_mm + element.h_mm
        if (left < bleed - 0.01 or element.y_mm < bleed - 0.01
                or right > geometry.total_w - bleed + 0.01
                or bottom > geometry.total_h - bleed + 0.01):
            outside.append(element.label or element.kind)
    if outside:
        out.append(
            "Bleed safety: " + ", ".join(outside) + " reach into the "
            f"{_mm(bleed)} bleed, which is cut off after printing. Pull them "
            "in if the text matters.")
    else:
        out.append(
            f"Bleed safety: every element stays at least {_mm(bleed)} inside "
            "the edge, so nothing important will be cut.")

    worst = None
    for element in cover.elements:
        if not element.visible or element.kind != "text":
            continue
        if not element.text.strip():
            continue
        behind = _background_for(element, project)
        reading = col.readability(element.color, behind)
        if worst is None or reading["ratio"] < worst[0]:
            worst = (reading["ratio"], element, reading)
    if worst is None:
        out.append("Contrast: no text on the cover to check yet.")
    else:
        ratio, element, reading = worst
        out.append(
            f"Contrast: the weakest pair is {element.label or 'an element'} at "
            f"{ratio}:1, rated {reading['grade'].lower()}. {reading['advice']}")
    return out
