"""
calculations.py -- geometry, paper and print maths for the Marathi book designer.

Everything in this module is pure Python: no wxPython, no PDF library, so it can
be unit tested on its own (see tools/selftest.py).

Units
-----
The app works in millimetres for layout (what a printer talks in) and points for
type (what a font is measured in). 1 inch = 25.4 mm = 72 pt.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

MM_PER_INCH = 25.4
PT_PER_INCH = 72.0


def mm_to_pt(mm: float) -> float:
    """Convert millimetres to PostScript points."""
    return float(mm) * PT_PER_INCH / MM_PER_INCH


def pt_to_mm(pt: float) -> float:
    """Convert PostScript points to millimetres."""
    return float(pt) * MM_PER_INCH / PT_PER_INCH


# ---------------------------------------------------------------------------
# Trim sizes (the finished size of one page after the press cuts it)
# ---------------------------------------------------------------------------

TRIM_SIZES: dict[str, tuple[float, float]] = {
    "A5 (148 x 210 mm)": (148.0, 210.0),
    "Demy 8vo (140 x 216 mm)": (140.0, 216.0),
    "Crown 8vo (127 x 190 mm)": (127.0, 190.0),
    "Royal 8vo (156 x 234 mm)": (156.0, 234.0),
    "Custom": (148.0, 210.0),
}

TRIM_ORDER: list[str] = list(TRIM_SIZES.keys())


# ---------------------------------------------------------------------------
# Paper
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Paper:
    """A paper stock.

    bulk is the bulk factor in cm3/g: thickness in mm of one sheet of
    1 gsm paper. Caliper (mm) = gsm * bulk / 1000.
    """

    name: str
    bulk: float
    note: str


PAPERS: dict[str, Paper] = {
    "NS Maplitho Cream": Paper(
        "NS Maplitho Cream", 1.50,
        "Cream book paper, the usual choice for Marathi novels and poetry."),
    "White Maplitho": Paper(
        "White Maplitho", 1.35,
        "White book paper, slightly thinner than cream for the same gsm."),
    "Art Paper (coated)": Paper(
        "Art Paper (coated)", 0.80,
        "Coated paper, thin and stiff. Used for picture sections and covers."),
}

PAPER_ORDER: list[str] = list(PAPERS.keys())

GSM_CHOICES: list[int] = [60, 70, 80, 100, 130, 170]
GSM_MIN = 60
GSM_MAX = 170

GLUE_ALLOWANCE_MM = 0.5
MIN_SPINE_FOR_TEXT_MM = 6.0
BLEED_MM = 3.0


def sheets_for_pages(pages: int) -> int:
    """One sheet of paper carries two pages, so round up."""
    if pages <= 0:
        return 0
    return int(math.ceil(pages / 2.0))


def caliper_mm(gsm: float, bulk: float) -> float:
    """Thickness of a single sheet of paper in millimetres."""
    return float(gsm) * float(bulk) / 1000.0


def spine_working(pages: int, gsm: float, bulk: float,
                  glue_mm: float = GLUE_ALLOWANCE_MM) -> dict:
    """The spine sum, spelled out, so the number can be checked by hand."""
    sheets = sheets_for_pages(pages)
    caliper = caliper_mm(gsm, bulk)
    boards = round(sheets * caliper, 2)
    return {
        "pages": pages,
        "sheets": sheets,
        "gsm": gsm,
        "bulk": bulk,
        "caliper_mm": round(caliper, 4),
        "boards_mm": boards,
        "glue_mm": glue_mm,
        "spine_mm": round(boards + glue_mm, 2) if pages > 0 else 0.0,
    }


def spine_width_mm(pages: int, gsm: float, bulk: float,
                   glue_mm: float = GLUE_ALLOWANCE_MM) -> float:
    """Spine width in mm from page count, paper bulk and gsm.

    sheets * caliper + glue allowance. This is an estimate: the press's own
    figure always wins, which is why the app has a manual override.
    """
    if pages <= 0:
        return 0.0
    return round(sheets_for_pages(pages) * caliper_mm(gsm, bulk) + glue_mm, 2)


def pages_to_multiple_of(pages: int, block: int = 4) -> int:
    """Round a page count up to the next multiple of block (4 for print)."""
    if pages <= 0:
        return 0
    return int(math.ceil(pages / block) * block)


# ---------------------------------------------------------------------------
# Full-wrap cover geometry
# ---------------------------------------------------------------------------

@dataclass
class CoverGeometry:
    """Where every zone of a full-wrap cover sits, in mm from the top-left
    corner of the bleed canvas."""

    trim_w: float
    trim_h: float
    spine_mm: float
    bleed_mm: float
    total_w: float
    total_h: float
    back_x: float
    spine_x: float
    front_x: float
    top_y: float

    @property
    def back_w(self) -> float:
        return self.trim_w

    @property
    def front_w(self) -> float:
        return self.trim_w

    @property
    def bottom_y(self) -> float:
        return self.bleed_mm + self.trim_h

    def zone_at(self, x_mm: float) -> str:
        """Name the zone (back cover, spine, front cover) at an x position."""
        if x_mm < self.spine_x:
            return "back cover"
        if x_mm < self.front_x:
            return "spine"
        return "front cover"

    def describe(self) -> str:
        return (
            f"Full wrap {self.total_w:.1f} mm wide by {self.total_h:.1f} mm high, "
            f"with {self.bleed_mm:.1f} mm bleed all round. "
            f"Back cover from {self.back_x:.1f} to {self.spine_x:.1f} mm, "
            f"spine from {self.spine_x:.1f} to {self.front_x:.1f} mm "
            f"({self.spine_mm:.1f} mm wide), "
            f"front cover from {self.front_x:.1f} to "
            f"{self.front_x + self.trim_w:.1f} mm.")


def cover_geometry(trim_w: float, trim_h: float, spine_mm: float,
                   bleed_mm: float = BLEED_MM) -> CoverGeometry:
    """Lay out bleed + back cover + spine + front cover + bleed."""
    spine_mm = max(0.0, float(spine_mm))
    bleed_mm = max(0.0, float(bleed_mm))
    total_w = bleed_mm * 2 + trim_w * 2 + spine_mm
    total_h = bleed_mm * 2 + trim_h
    back_x = bleed_mm
    spine_x = bleed_mm + trim_w
    front_x = spine_x + spine_mm
    return CoverGeometry(
        trim_w=float(trim_w), trim_h=float(trim_h), spine_mm=spine_mm,
        bleed_mm=bleed_mm, total_w=total_w, total_h=total_h,
        back_x=back_x, spine_x=spine_x, front_x=front_x, top_y=bleed_mm)


# ---------------------------------------------------------------------------
# Interior text block
# ---------------------------------------------------------------------------

@dataclass
class TextBlock:
    """The live area of a body page."""

    width_mm: float
    height_mm: float
    inner_mm: float
    outer_mm: float
    top_mm: float
    bottom_mm: float

    def left_mm(self, page_number: int) -> float:
        """Left edge of the text on this page.

        Odd (right hand, recto) pages are bound on the left, so the wider
        inner margin sits on the left; even pages mirror it.
        """
        return self.inner_mm if page_number % 2 == 1 else self.outer_mm


def text_block(trim_w: float, trim_h: float, top_mm: float, bottom_mm: float,
               outer_mm: float, gutter_extra_mm: float) -> TextBlock:
    """Build the text block from trim size and margins.

    The gutter is added to the outer margin to give the inner margin, so the
    text block width stays the same on both sides of the spread.
    """
    inner = float(outer_mm) + max(0.0, float(gutter_extra_mm))
    width = float(trim_w) - inner - float(outer_mm)
    height = float(trim_h) - float(top_mm) - float(bottom_mm)
    return TextBlock(
        width_mm=max(20.0, width), height_mm=max(20.0, height),
        inner_mm=inner, outer_mm=float(outer_mm),
        top_mm=float(top_mm), bottom_mm=float(bottom_mm))


# ---------------------------------------------------------------------------
# Colour maths used by the contrast checker
# ---------------------------------------------------------------------------

def _clamp_pct(value: float) -> float:
    return max(0.0, min(100.0, float(value)))


def cmyk_to_rgb(cmyk) -> tuple[int, int, int]:
    """Rough on-screen preview of a CMYK ink mix.

    This is the naive conversion a monitor shows. Real press output depends on
    the press's ICC profile, so treat it as a preview only.
    """
    c, m, y, k = (_clamp_pct(v) / 100.0 for v in cmyk)
    r = (1.0 - c) * (1.0 - k)
    g = (1.0 - m) * (1.0 - k)
    b = (1.0 - y) * (1.0 - k)
    return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))


def rgb_to_hex(rgb) -> str:
    return "#%02X%02X%02X" % tuple(int(v) for v in rgb)


def _linear(channel: float) -> float:
    channel = channel / 255.0
    if channel <= 0.03928:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb) -> float:
    r, g, b = (_linear(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(cmyk_a, cmyk_b) -> float:
    """WCAG contrast ratio between two ink mixes, as shown on screen."""
    la = relative_luminance(cmyk_to_rgb(cmyk_a))
    lb = relative_luminance(cmyk_to_rgb(cmyk_b))
    lighter, darker = max(la, lb), min(la, lb)
    return round((lighter + 0.05) / (darker + 0.05), 2)


def total_ink(cmyk) -> float:
    """Total area coverage, in percent. Offset presses usually cap at 300-340."""
    return round(sum(_clamp_pct(v) for v in cmyk), 1)


def readability_verdict(ratio: float) -> tuple[str, str]:
    """Grade a contrast ratio and give the advice that goes with it."""
    if ratio >= 7.0:
        return ("Excellent", "Readable for everyone, including in dim light.")
    if ratio >= 4.5:
        return ("Good", "Meets the usual accessibility minimum for body text.")
    if ratio >= 3.0:
        return ("Large text only",
                "Only safe for big headings, not for body text or small print.")
    return ("Poor", "Too close for print. Change the text or the background "
                    "colour before sending this to the press.")


# ---------------------------------------------------------------------------
# Cover text fit estimates (used by the cover summary and warnings)
# ---------------------------------------------------------------------------

AVG_GLYPH_WIDTH_RATIO = 0.62  # rough average advance for Devanagari at 1 em


def estimate_text_width_mm(text: str, font_pt: float) -> float:
    """Rough width of a line of Devanagari text in millimetres."""
    return len(text) * pt_to_mm(font_pt) * AVG_GLYPH_WIDTH_RATIO


def spine_text_check(spine_mm: float, trim_h: float, font_pt: float,
                     text: str) -> dict:
    """Can this text live on this spine?"""
    available_mm = max(0.0, trim_h - 20.0)
    estimated_mm = estimate_text_width_mm(text, font_pt)
    result = {
        "spine_mm": round(spine_mm, 2),
        "min_spine_mm": MIN_SPINE_FOR_TEXT_MM,
        "available_mm": round(available_mm, 1),
        "estimated_mm": round(estimated_mm, 1),
        "ok": True,
        "message": "",
    }
    if spine_mm < MIN_SPINE_FOR_TEXT_MM:
        result["ok"] = False
        result["message"] = (
            f"The spine is {spine_mm:.1f} mm, which is under the "
            f"{MIN_SPINE_FOR_TEXT_MM:.0f} mm needed for text, so the title "
            "and author are left off the spine. Thicken the book, or choose a "
            "thicker paper, if the spine must carry them.")
    elif estimated_mm > available_mm:
        result["ok"] = False
        result["message"] = (
            f"Spine text needs about {estimated_mm:.0f} mm of spine height but "
            f"only {available_mm:.0f} mm is available. Shorten the title or "
            "use a smaller size.")
    else:
        result["message"] = (
            f"Spine text fits: about {estimated_mm:.0f} mm of the "
            f"{available_mm:.0f} mm available at {font_pt:g} pt.")
    return result
