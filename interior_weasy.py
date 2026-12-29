"""
interior_weasy.py -- build the inside of the book as HTML, then print it to PDF
with WeasyPrint.

Why HTML and CSS rather than drawing each line by hand: WeasyPrint lays the page
out with Pango, the same engine GTK uses for Devanagari, so conjuncts, matras
and velantis are shaped correctly and the headstroke sits where it belongs.
Line breaking, justification, page breaks and page numbers are the layout
engine's job, which is what it is good at.

The pieces that make it a book rather than a web page:

  @page :left / :right   mirrored margins, so the binding edge always has the
                         gutter and the text block is the same width either way
  named pages            the title page carries no folio, front matter uses
                         roman numerals, the body restarts at 1
  break-before: right    a chapter opens on a right hand page, with a blank
                         left hand page inserted when the count is wrong
  target-counter()       the contents page prints real page numbers, taken from
                         the pages the chapters actually landed on

Colours are written with device-cmyk(), so the PDF stores ink percentages and
never converts anything to RGB.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import Callable, Optional

import calculations as calc
import colors as col
import fonts
import project as proj


def _mm(value: float) -> str:
    return f"{value:.2f}mm"


def _cmyk(color) -> str:
    c, m, y, k = col.as_cmyk(color)
    return f"device-cmyk({c / 100:.4f} {m / 100:.4f} {y / 100:.4f} {k / 100:.4f})"


def _font_url(path: Optional[Path]) -> str:
    if path is None:
        return ""
    return path.resolve().as_uri()


def _css(project: proj.Project) -> str:
    interior = project.interior
    trim_w, trim_h = project.trim_mm()
    block = project.text_block()
    body_key = interior.body_font
    heading_key = interior.heading_font
    text_ink = _cmyk(interior.text_color)
    # The chosen family first, then a Devanagari face, then a Latin face. That
    # chain is what keeps a mixed paragraph whole: an English word inside a
    # Marathi sentence, or Devanagari inside an English book, is caught by the
    # next family instead of printing as a blank or a box.
    body_stack = fonts.stack(body_key, "Body")
    heading_stack = fonts.stack(heading_key, "Head")
    # The body always counts from one, because the front matter either has its
    # own roman sequence or no folio at all. A counter-reset on the section
    # itself does nothing in WeasyPrint; a named page does the work, and it
    # needs a selector stronger than the later .poem rule.
    page_numbering_css = ("@page body { counter-reset: page 1; }\n"
                          "div.body-numbered { page: body; }")
    folio = _folio_css(interior, heading_stack, text_ink)

    return f"""
{fonts.stack_css(body_key, "Body")}
{fonts.stack_css(heading_key, "Head")}

@page {{
  size: {_mm(trim_w)} {_mm(trim_h)};
  margin-top: {_mm(block.top_mm)};
  margin-bottom: {_mm(block.bottom_mm)};
}}
@page :right {{ margin-left: {_mm(block.inner_mm)}; margin-right: {_mm(block.outer_mm)}; }}
@page :left  {{ margin-left: {_mm(block.outer_mm)}; margin-right: {_mm(block.inner_mm)}; }}

{page_numbering_css}
{folio}
@page title {{ {_no_folio_css()} }}
@page :blank {{ {_no_folio_css()} }}

html {{ font-family: {body_stack}; font-size: {interior.body_size_pt:g}pt;
        line-height: {interior.leading_pt / interior.body_size_pt:.3f};
        color: {text_ink}; }}
body {{ margin: 0; }}
p {{ margin: 0 0 {calc.pt_to_mm(interior.leading_pt) * 0.45:.2f}mm 0;
     text-align: justify; }}
h1, h2 {{ font-family: {heading_stack}; font-weight: bold; text-align: center;
          margin: 0 0 6mm 0; }}
h1 {{ font-size: {interior.heading_size_pt:g}pt; }}
.chapter {{ break-before: right; }}
.chapter-plain {{ break-before: page; }}
.title-page {{ page: title; break-before: auto; text-align: center;
  height: {block.height_mm:.2f}mm; display: flex; flex-direction: column;
  justify-content: space-between; }}
.title-page .top {{ padding-top: {block.height_mm * 0.16:.1f}mm; }}
.title-page .book-title {{ font-family: {heading_stack}; font-weight: bold;
  font-size: {max(20.0, min(34.0, interior.heading_size_pt * 1.8)):g}pt;
  margin: 0 0 6mm 0; }}
.title-page .subtitle {{ font-size: 14pt; margin: 0 0 4mm 0; }}
.title-page .author {{ font-family: {heading_stack}; font-weight: bold;
  font-size: 15pt; }}
.title-page .publisher {{ font-size: 10pt; }}
.spacer {{ height: {block.height_mm * 0.55:.1f}mm; }}
.spacer-small {{ height: {block.height_mm * 0.42:.1f}mm; }}
.copyright {{ page: front; break-before: right; font-size: 9pt;
  line-height: 1.45; text-align: center; }}
.copyright .spacer {{ height: {block.height_mm * 0.62:.1f}mm; }}
.front {{ page: front; }}
.front h1 {{ break-before: right; }}
.dedication {{ page: front; break-before: right; text-align: center; }}
.dedication .spacer {{ height: {block.height_mm * 0.32:.1f}mm; }}
.dedication h1 {{ font-size: 13pt; margin-bottom: 4mm; }}
.dedication p {{ text-align: center; font-size: 12pt;
  line-height: {19 / 12:.3f}; margin: 0; }}
.toc {{ page: front; break-before: right; }}
.toc h1 {{ break-before: auto; }}
.toc ol {{ list-style: none; margin: 0; padding: 0; }}
.toc li {{ margin: 0 0 2.2mm 0; }}
.toc a {{ color: {text_ink}; text-decoration: none; }}
.toc a::after {{ content: " " leader(".") " " target-counter(attr(href), page); }}
.body-first {{ counter-reset: page 1; }}
.body-start h1.chapter:first-child {{ break-before: auto; }}
.poem {{ page: auto; }}
.poem p {{ text-align: center; margin: 0; white-space: pre-line; }}
.blank {{ break-before: page; }}
"""


FOLIO_BOXES: dict[str, tuple[str, str]] = {
    # placement: (right hand page, left hand page)
    "bottom-center": ("bottom-center", "bottom-center"),
    "top-center": ("top-center", "top-center"),
    "outer-bottom": ("bottom-right", "bottom-left"),
    "inner-bottom": ("bottom-left", "bottom-right"),
    "outer-top": ("top-right", "top-left"),
    "inner-top": ("top-left", "top-right"),
    "left-bottom": ("bottom-left", "bottom-left"),
    "right-bottom": ("bottom-right", "bottom-right"),
}
ALL_FOLIO_BOXES = ("top-left", "top-center", "top-right",
                   "bottom-left", "bottom-center", "bottom-right")


def _no_folio_css() -> str:
    """Silence every margin box a page number could be sitting in."""
    return " ".join(f"@{box} {{ content: none; }}" for box in ALL_FOLIO_BOXES)


def _folio_css(interior, heading_stack: str, text_ink: str) -> str:
    """The page number rules for the chosen placement."""
    if not interior.show_page_numbers:
        return ""
    right_box, left_box = FOLIO_BOXES.get(
        interior.page_number_placement, FOLIO_BOXES["bottom-center"])
    style = (f"font-family: {heading_stack}; font-size: 9pt; color: {text_ink};")

    def rule(box: str, content: str) -> str:
        return f"@{box} {{ content: {content}; {style} }}"

    parts = [f"@page :right {{ {rule(right_box, 'counter(page)')} }}",
             f"@page :left {{ {rule(left_box, 'counter(page)')} }}"]
    if interior.number_front_matter:
        # Front matter has its own small roman sequence, as the switch says.
        parts.append("@page front { counter-increment: frontpage; "
                     + rule("bottom-center", "counter(frontpage, lower-roman)")
                     + " }")
    return "\n".join(parts)


def _title_page(project: proj.Project) -> str:
    details = project.details
    publisher = ", ".join(part.strip() for part in
                          (details.publisher, details.place) if part.strip())
    subtitle = (f'<div class="subtitle">{html.escape(details.subtitle)}</div>'
                if details.subtitle.strip() else "")
    author = (f'<div class="author">{html.escape(details.author)}</div>'
              if details.author.strip() else "")
    publisher_html = (f'<div class="publisher">{html.escape(publisher)}</div>'
                      if publisher else "")
    return (
        '<section class="title-page">'
        f'<div class="top"><div class="book-title">'
        f'{html.escape(details.title or "पुस्तकाचं नाव")}</div>{subtitle}</div>'
        f'<div class="bottom">{author}{publisher_html}</div>'
        "</section>")


def _copyright_page(project: proj.Project) -> str:
    text = html.escape(project.details.copyright_line()).replace("\n", "<br>")
    return (f'<section class="copyright"><div class="spacer"></div>'
            f"<div>{text}</div></section>")


def _paragraphs(text: str) -> str:
    blocks = [block.strip() for block in text.split("\n\n") if block.strip()]
    return "".join(f"<p>{html.escape(block)}</p>" for block in blocks)


def build_html(project: proj.Project) -> str:
    """The whole book as one HTML document."""
    interior = project.interior
    parts: list[str] = []
    body_started = False
    # The contents page comes before the chapters, so the entry list has to be
    # built from the whole book first, not collected as the pages are written.
    toc_entries: list[tuple[str, str]] = [
        (f"sec-{index}", section.heading.strip())
        for index, section in enumerate(project.sections)
        if section.kind in ("chapter", "poem", "preface")
        and section.include_in_toc and section.heading.strip()
        and not section.is_empty()]

    def anchor(index: int) -> str:
        return f"sec-{index}"

    for index, section in enumerate(project.sections):
        if section.is_empty():
            continue
        if section.kind == "title":
            parts.append(_title_page(project))
        elif section.kind == "copyright":
            parts.append(_copyright_page(project))
        elif section.kind == "dedication":
            body = section.body.strip() or project.details.dedication.strip()
            heading = (f"<h1>{html.escape(section.heading)}</h1>"
                       if section.heading.strip() else "")
            parts.append(
                f'<section class="dedication"><div class="spacer"></div>'
                f"{heading}{_paragraphs(body) if body else ''}</section>")
        elif section.kind == "toc":
            entries = "".join(
                f'<li><a href="#{target}">{html.escape(label)}</a></li>'
                for target, label in toc_entries)
            heading = section.heading.strip() or "अनुक्रमणिका"
            parts.append(
                f'<section class="toc"><h1>{html.escape(heading)}</h1>'
                f"<ol>{entries}</ol></section>")
        elif section.kind == "blank":
            parts.append('<section class="blank"></section>')
        else:
            is_poem = section.kind == "poem"
            body = section.body.strip()
            if not body and section.kind == "preface":
                body = project.details.preface.strip()
            heading = (f"<h1>{html.escape(section.heading)}</h1>"
                       if section.heading.strip() else "")
            if is_poem:
                content = (f'<p>{html.escape(body)}</p>' if body else "")
                klass = "poem"
            else:
                content = _paragraphs(body) if body else ""
                klass = "chapter" if section.kind == "chapter" else "chapter-plain"
            starts_odd = (section.start_on_odd_page
                          and interior.chapter_starts_on_odd_page)
            if starts_odd:
                klass += " chapter"
            if not body_started and section.kind in ("chapter", "poem", "preface"):
                # The first piece of the book keeps its page break. It used to
                # lose it, on the assumption that the front matter always ends
                # at the foot of a page; when a contents page came last, the
                # first poem then began underneath the contents list.
                body_started = True
                heading = ('<div class="body-numbered"></div>'
                           + heading.replace("<h1>", '<h1 class="body-first">'))
            parts.append(
                f'<section class="{klass.strip()}" id="{anchor(index)}">'
                f"{heading}{content}</section>")

    title = html.escape(project.book_title())
    return (
        '<!doctype html><html lang="mr"><head><meta charset="utf-8">'
        f"<title>{title}</title><style>{_css(project)}</style></head>"
        f"<body>{''.join(parts)}</body></html>")


def render(project: proj.Project, out_path: str | Path,
           report: Optional[Callable[[str], None]] = None) -> int:
    """Write the interior PDF and return the page count."""
    from weasyprint import HTML

    report = report or (lambda message: None)
    report("Laying out the interior with WeasyPrint")
    document = HTML(string=build_html(project)).render()
    pages = len(document.pages)
    page = document.pages[0]
    width_mm = page.width * 25.4 / 96.0
    height_mm = page.height * 25.4 / 96.0
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    document.write_pdf(str(out_path))
    report(f"Interior written: {pages} pages")
    return {"pages": pages, "width_mm": round(width_mm, 2),
            "height_mm": round(height_mm, 2)}


def count_pages(project: proj.Project) -> int:
    """How many pages the book makes, without writing a file."""
    from weasyprint import HTML

    return len(HTML(string=build_html(project)).render().pages)
