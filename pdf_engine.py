"""
pdf_engine.py -- export the two PDFs and check what came out.

The two exporters live in interior_weasy.py and cover_weasy.py, which build the
pages as HTML and print them with WeasyPrint, so Devanagari is shaped by Pango
and comes out joined the way a Marathi book needs.

This module is the door the app knocks on: it picks the work, runs it, adds the
warnings a press cares about, and then reads the finished PDF back to confirm
that the drawing operators really are CMYK (k / K) and not RGB (rg / RG).
"""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

import calculations as calc
import colors as col
import cover_weasy
import interior_weasy
import project as proj


@dataclass
class PdfCheck:
    path: Path
    pages: int = 0
    width_mm: float = 0.0
    height_mm: float = 0.0
    cmyk_ops: int = 0
    rgb_ops: int = 0
    problems: list[str] = field(default_factory=list)

    @property
    def colours_are_cmyk(self) -> bool:
        return self.rgb_ops == 0

    def describe(self) -> str:
        size = f"{self.width_mm:.1f} by {self.height_mm:.1f} mm"
        colour = ("all colours CMYK" if self.colours_are_cmyk
                  else f"{self.rgb_ops} RGB colour operations found")
        return f"{self.pages} page(s), {size}; {colour}"


@dataclass
class InteriorResult:
    path: Optional[Path]
    pages: int
    warnings: list[str] = field(default_factory=list)
    sections_skipped: list[str] = field(default_factory=list)

    def summary(self) -> str:
        text = f"Interior PDF: {self.pages} pages"
        if self.path:
            text += f", saved to {self.path}"
        return text


@dataclass
class CoverResult:
    path: Optional[Path]
    guides_path: Optional[Path] = None
    warnings: list[str] = field(default_factory=list)
    width_mm: float = 0.0
    height_mm: float = 0.0
    spine_mm: float = 0.0

    def summary(self) -> str:
        text = (f"Cover PDF: {self.width_mm:.1f} by {self.height_mm:.1f} mm, "
                f"spine {self.spine_mm:.1f} mm")
        if self.path:
            text += f", saved to {self.path}"
        return text


def _decompress_streams(data: bytes) -> list[bytes]:
    """Every FlateDecode stream in the PDF, decompressed."""
    streams = []
    for match in re.finditer(rb"stream\r?\n", data):
        start = match.end()
        end = data.find(b"endstream", start)
        if end < 0:
            continue
        try:
            streams.append(zlib.decompress(data[start:end]))
        except zlib.error:
            continue
    return streams


def _media_box_mm(data: bytes) -> tuple[float, float]:
    match = re.search(
        rb"/MediaBox\s*\[\s*([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s*\]",
        data)
    if not match:
        return (0.0, 0.0)
    width_pt = float(match.group(3)) - float(match.group(1))
    height_pt = float(match.group(4)) - float(match.group(2))
    return (round(calc.pt_to_mm(width_pt), 2), round(calc.pt_to_mm(height_pt), 2))


def check_pdf(path: str | Path, pages: int = 0, width_mm: float = 0.0,
              height_mm: float = 0.0) -> PdfCheck:
    """Read a finished PDF back and report what is really inside it.

    WeasyPrint writes compressed object streams, so the page count and page
    size come from the layout that produced the file; the colour check reads
    the file itself.
    """
    path = Path(path)
    data = path.read_bytes()
    check = PdfCheck(path=path)
    check.pages = pages
    if width_mm:
        check.width_mm, check.height_mm = width_mm, height_mm
    else:
        check.width_mm, check.height_mm = _media_box_mm(data)
    if b"/DeviceRGB" in data:
        check.problems.append(
            "The file declares an RGB colour space. A press wants CMYK only.")

    text = b"\n".join(_decompress_streams(data))
    # Two ways CMYK shows up: the four-number k / K operator, and WeasyPrint's
    # "/DeviceCMYK cs" with scn. RGB would be rg / RG or /DeviceRGB.
    check.cmyk_ops = (
        len(re.findall(rb"/DeviceCMYK\s+cs", text))
        + len(re.findall(
            rb"(?<![\d.])\d*\.?\d+\s+\d*\.?\d+\s+\d*\.?\d+\s+"
            rb"\d*\.?\d+\s+[kK]\b", text)))
    check.rgb_ops = (
        len(re.findall(rb"/DeviceRGB\s+cs", text))
        + len(re.findall(
            rb"(?<![\d.])\d*\.?\d+\s+\d*\.?\d+\s+\d*\.?\d+\s+"
            rb"(?:rg|RG)\b", text)))

    if check.rgb_ops:
        check.problems.append(
            f"{check.rgb_ops} RGB colour operations were found. A press wants "
            "CMYK only, so this file is not ready to send.")
    if check.width_mm <= 0:
        check.problems.append("The page size could not be read from the file.")
    return check


def _cover_warnings(project: proj.Project) -> list[str]:
    """The things a press or a reader would otherwise be surprised by."""
    warnings: list[str] = []
    geometry = project.geometry()
    cover = project.cover
    if geometry.spine_mm <= 0:
        warnings.append(
            "The spine is 0 mm because no page count is known yet. Count the "
            "pages, or type the spine width from the press, before sending the "
            "cover anywhere.")
    if cover.spine_mode != "none" and geometry.spine_mm > 0:
        if cover.spine_mode == "custom":
            title, author = cover.spine_title.strip(), cover.spine_author.strip()
        else:
            title = project.details.title.strip()
            author = project.details.author.strip()
        text = "   ".join(part for part in (title, author) if part)
        if text:
            if geometry.spine_mm < calc.MIN_SPINE_FOR_TEXT_MM:
                warnings.append(
                    f"The spine is {geometry.spine_mm:.1f} mm, which is too "
                    f"thin for text, so the title and author were left off the "
                    f"spine. Text needs at least "
                    f"{calc.MIN_SPINE_FOR_TEXT_MM:.0f} mm.")
            else:
                check = calc.spine_text_check(geometry.spine_mm, geometry.trim_h,
                                              cover.spine_font_pt, text)
                if not check["ok"]:
                    warnings.append(check["message"])
    if cover.show_barcode:
        warnings.append(
            "The barcode on the back cover is a placeholder box, not a real "
            "barcode. The ISBN barcode has to be generated and pasted in "
            "before the cover goes to press.")
    if cover.front_image_path.strip():
        warnings.append(
            "The front cover picture is used as it is. If it is an RGB file, "
            "ask the press to convert it to CMYK, or the printed colours will "
            "not match the screen.")
    for element in cover.elements:
        if element.kind == "image" and not cover.front_image_path.strip():
            warnings.append(
                "The cover has a picture box but no picture chosen yet, so a "
                "grey placeholder is drawn there.")
            break
    return warnings


def default_paths(project: proj.Project, folder: str | Path) -> tuple[Path, Path, Path]:
    folder = Path(folder)
    stem = project.suggested_stem()
    return (folder / f"{stem} - interior.pdf",
            folder / f"{stem} - cover.pdf",
            folder / f"{stem} - cover guides.pdf")


def export_interior(project: proj.Project, path: str | Path,
                    report: Optional[Callable[[str], None]] = None):
    """Write the interior PDF and return (result, check)."""
    info = interior_weasy.render(project, path, report=report)
    pages = info["pages"]
    project.measured_pages = pages
    result = InteriorResult(path=Path(path), pages=pages)
    result.sections_skipped = [section.label() for section in project.sections
                               if section.is_empty()]
    check = check_pdf(path, pages, info["width_mm"], info["height_mm"])
    result.warnings.extend(check.problems)
    return result, check


def export_cover(project: proj.Project, path: str | Path,
                 guides_path: Optional[str | Path] = None,
                 report: Optional[Callable[[str], None]] = None):
    """Write the cover PDF (and the optional guides copy)."""
    info = cover_weasy.render(project, path, guides_path, report=report)
    result = CoverResult(path=Path(path),
                         guides_path=info["guides_path"],
                         warnings=_cover_warnings(project),
                         width_mm=info["width_mm"],
                         height_mm=info["height_mm"],
                         spine_mm=info["spine_mm"])
    check = check_pdf(path, 1, info["width_mm"], info["height_mm"])
    result.warnings.extend(check.problems)
    return result, check
