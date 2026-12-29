"""
project.py -- the book project: what is on the page, saved as JSON.

The whole app is driven by one Project object. Every panel edits part of it,
every exporter reads it, and Save writes it to a .json file so the book can be
reopened weeks later and carried on.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Optional

import calculations as calc
import colors as col

SCHEMA_VERSION = 1

SECTION_KINDS: list[str] = [
    "title", "copyright", "dedication", "preface", "toc",
    "chapter", "poem", "blank",
]

SECTION_LABELS: dict[str, str] = {
    "title": "Title page",
    "copyright": "Copyright page",
    "dedication": "Dedication",
    "preface": "Preface",
    "toc": "Contents (auto generated)",
    "chapter": "Chapter",
    "poem": "Poem",
    "blank": "Blank page",
}

# Where the page number sits. "outer" and "inner" mirror themselves on left
# and right hand pages; the rest sit in the same place on both.
PAGE_NUMBER_PLACEMENTS: list[tuple[str, str]] = [
    ("bottom-center", "Centred at the foot of the page"),
    ("top-center", "Centred at the head of the page"),
    ("outer-bottom", "Outer corner, at the foot"),
    ("inner-bottom", "Inner corner, at the foot"),
    ("outer-top", "Outer corner, at the head"),
    ("inner-top", "Inner corner, at the head"),
    ("left-bottom", "Left hand side, at the foot, on every page"),
    ("right-bottom", "Right hand side, at the foot, on every page"),
]
PAGE_NUMBER_KEYS = [key for key, _ in PAGE_NUMBER_PLACEMENTS]
PAGE_NUMBER_LABELS = dict(PAGE_NUMBER_PLACEMENTS)
DEFAULT_PAGE_NUMBER_PLACEMENT = "bottom-center"

SPINE_MODES = ["auto", "custom", "none"]
SPINE_MODE_LABELS = {
    "auto": "Automatic: book title and author",
    "custom": "Custom spine text",
    "none": "Leave the spine blank",
}


def _num(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _font_key(value) -> str:
    """A font key from a saved project, with the old serif/sans names mapped."""
    import fonts
    text = _text(value) if callable(globals().get("_text")) else str(value or "")
    old_names = {"serif": fonts.DEFAULT_BODY, "sans": fonts.DEFAULT_HEADING}
    text = old_names.get(text, text)
    return text if text in fonts.FAMILIES else fonts.DEFAULT_BODY


def _text(value: Any, default: str = "") -> str:
    if value is None:
        return default
    return str(value)


def _placement(value) -> str:
    """A page number placement from a saved project, default if unknown."""
    text = str(value or "").strip()
    return text if text in PAGE_NUMBER_KEYS else DEFAULT_PAGE_NUMBER_PLACEMENT


def _bool(value: Any, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on")
    if value is None:
        return default
    return bool(value)


@dataclass
class BookDetails:
    """The words that identify the book, used on the cover and front matter."""

    title: str = ""
    subtitle: str = ""
    author: str = ""
    publisher: str = ""
    place: str = ""
    year: str = ""
    isbn: str = ""
    price: str = ""
    blurb: str = ""
    author_bio: str = ""
    dedication: str = ""
    preface: str = ""
    copyright_text: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "BookDetails":
        data = data or {}
        blank = cls()
        return cls(**{name: _text(data.get(name, getattr(blank, name)))
                      for name in blank.to_dict()})

    def copyright_line(self) -> str:
        if self.copyright_text.strip():
            return self.copyright_text.strip()
        parts = []
        if self.author.strip():
            parts.append(f"Copyright {self.year or ''} {self.author}".replace("  ", " ").strip())
        if self.publisher.strip():
            publisher = self.publisher.strip()
            if self.place.strip():
                publisher = f"{publisher}, {self.place.strip()}"
            parts.append(publisher)
        if self.isbn.strip():
            parts.append(f"ISBN {self.isbn.strip()}")
        if self.price.strip():
            parts.append(f"Price {self.price.strip()}")
        parts.append("All rights reserved.")
        return "\n".join(parts)


@dataclass
class InteriorSettings:
    """How the inside of the book is set."""

    trim_name: str = "A5 (148 x 210 mm)"
    custom_width_mm: float = 148.0
    custom_height_mm: float = 210.0
    paper_name: str = "NS Maplitho Cream"
    gsm: int = 80
    top_margin_mm: float = 18.0
    bottom_margin_mm: float = 20.0
    outer_margin_mm: float = 15.0
    gutter_extra_mm: float = 10.0
    body_font: str = "noto_serif"     # a key from fonts.FAMILIES
    heading_font: str = "noto_sans"
    body_size_pt: float = 11.0
    leading_pt: float = 17.0
    heading_size_pt: float = 18.0
    text_color: dict = field(default_factory=lambda: col.make_color("Black"))
    show_page_numbers: bool = True
    page_number_placement: str = DEFAULT_PAGE_NUMBER_PLACEMENT
    number_front_matter: bool = True
    chapter_starts_on_odd_page: bool = True

    def trim_mm(self) -> tuple[float, float]:
        if self.trim_name in calc.TRIM_SIZES and self.trim_name != "Custom":
            return calc.TRIM_SIZES[self.trim_name]
        return (max(80.0, float(self.custom_width_mm)),
                max(80.0, float(self.custom_height_mm)))

    def paper(self) -> calc.Paper:
        return calc.PAPERS.get(self.paper_name, calc.PAPERS["NS Maplitho Cream"])

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "InteriorSettings":
        data = data or {}
        base = cls()
        return cls(
            trim_name=_text(data.get("trim_name"), base.trim_name),
            custom_width_mm=_num(data.get("custom_width_mm"), base.custom_width_mm),
            custom_height_mm=_num(data.get("custom_height_mm"), base.custom_height_mm),
            paper_name=_text(data.get("paper_name"), base.paper_name),
            gsm=int(_num(data.get("gsm"), base.gsm)),
            top_margin_mm=_num(data.get("top_margin_mm"), base.top_margin_mm),
            bottom_margin_mm=_num(data.get("bottom_margin_mm"), base.bottom_margin_mm),
            outer_margin_mm=_num(data.get("outer_margin_mm"), base.outer_margin_mm),
            gutter_extra_mm=_num(data.get("gutter_extra_mm"), base.gutter_extra_mm),
            body_font=_font_key(data.get("body_font") or base.body_font),
            heading_font=_font_key(data.get("heading_font") or base.heading_font),
            body_size_pt=_num(data.get("body_size_pt"), base.body_size_pt),
            leading_pt=_num(data.get("leading_pt"), base.leading_pt),
            heading_size_pt=_num(data.get("heading_size_pt"), base.heading_size_pt),
            text_color=data.get("text_color") or col.make_color("Black"),
            show_page_numbers=_bool(data.get("show_page_numbers"), True),
            page_number_placement=_placement(data.get("page_number_placement")),
            number_front_matter=_bool(data.get("number_front_matter"), True),
            chapter_starts_on_odd_page=_bool(
                data.get("chapter_starts_on_odd_page"), True),
        )


@dataclass
class Section:
    """One part of the book: title page, a chapter, a poem, the contents..."""

    kind: str = "chapter"
    heading: str = ""
    body: str = ""
    start_on_odd_page: bool = True
    include_in_toc: bool = True

    def label(self) -> str:
        kind = SECTION_LABELS.get(self.kind, self.kind.title())
        if self.heading.strip():
            return f"{kind}: {self.heading.strip()}"
        return kind

    def is_empty(self) -> bool:
        return (self.kind in ("chapter", "poem", "preface", "dedication")
                and not self.heading.strip() and not self.body.strip())

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Section":
        data = data or {}
        kind = _text(data.get("kind"), "chapter")
        if kind not in SECTION_KINDS:
            kind = "chapter"
        return cls(
            kind=kind,
            heading=_text(data.get("heading")),
            body=_text(data.get("body")),
            start_on_odd_page=_bool(data.get("start_on_odd_page"), True),
            include_in_toc=_bool(data.get("include_in_toc"), True),
        )


@dataclass
class CoverElement:
    """One piece of artwork on the full-wrap cover, placed in millimetres from
    the top-left corner of the bleed canvas."""

    kind: str = "text"            # text, panel, image, barcode
    label: str = ""
    text: str = ""
    anchor: str = "front"         # front, back, spine, canvas
    x_mm: float = 0.0
    y_mm: float = 0.0
    w_mm: float = 60.0
    h_mm: float = 20.0
    font_pt: float = 12.0
    # A face of its own for this piece of text. Empty means "the cover's font",
    # which is what every cover did before this could be chosen per element.
    font_key: str = ""
    bold: bool = False
    color: dict = field(default_factory=lambda: col.make_color("Black"))
    align: str = "center"          # left, center, right
    valign: str = "middle"         # top, middle, bottom
    rotation: int = 0              # 0, 90, 270
    visible: bool = True

    # -- pictures -----------------------------------------------------------
    # The picture itself, and what has been done to it. The numbers are the ones
    # a person types; the picture work happens in image_ops.py.
    image_path: str = ""
    crop_left_pct: float = 0.0
    crop_top_pct: float = 0.0
    crop_w_pct: float = 100.0
    crop_h_pct: float = 100.0
    brightness: float = 0.0       # -100 to 100, 0 is unchanged
    contrast: float = 0.0
    saturation: float = 0.0
    greyscale: bool = False
    blur_mm: float = 0.0
    overlay_color: Optional[dict] = None
    overlay_pct: float = 0.0
    bg_color: Optional[dict] = None
    bg_tolerance: float = 0.0
    # Soft edges: the picture's border dissolves into the cover's own
    # background colour, so it reads as light on the page rather than a
    # photograph sitting in a box. Zero means a hard edge, as before.
    edge_fade_pct: float = 0.0

    # -- shapes -------------------------------------------------------------
    # kind == "shape": a filled rectangle, an ellipse, or a line of the chosen
    # thickness. The colour is element.color, as it is for panels.
    shape: str = "rectangle"       # rectangle, ellipse, line
    line_width_mm: float = 1.0

    # -- text effects -------------------------------------------------------
    letter_spacing_pt: float = 0.0
    line_spacing_pct: float = 125.0
    outline_color: Optional[dict] = None
    outline_width_mm: float = 0.0
    shadow_color: Optional[dict] = None
    shadow_x_mm: float = 1.0
    shadow_y_mm: float = 1.0

    def zone_name(self) -> str:
        return {"front": "front cover", "back": "back cover",
                "spine": "spine", "canvas": "whole cover"}.get(
                    self.anchor, self.anchor)

    def abs_x_mm(self, geometry) -> float:
        """Absolute x on the wrap: the anchor zone's left edge plus the offset."""
        offsets = {"front": geometry.front_x, "back": geometry.back_x,
                   "spine": geometry.spine_x, "canvas": 0.0}
        return offsets.get(self.anchor, geometry.front_x) + float(self.x_mm)

    def describe(self) -> str:
        bits = [self.label or self.kind.title()]
        if self.kind == "shape":
            bits.append({"ellipse": "an ellipse", "line": "a line"}.get(
                self.shape, "a rectangle"))
            if self.shape == "line":
                bits.append(f"{self.line_width_mm:g} mm thick")
        if self.kind == "text" and self.outline_width_mm:
            bits.append(f"outlined by {self.outline_width_mm:g} millimetres")
        if self.kind == "text" and self.shadow_color and (
                self.shadow_x_mm or self.shadow_y_mm):
            bits.append("with a shadow")
        if self.text.strip():
            snippet = self.text.strip().replace("\n", " ")
            if len(snippet) > 30:
                snippet = snippet[:30] + "..."
            bits.append(f'"{snippet}"')
        bits.append(f"{self.w_mm:g} mm wide")
        if self.kind == "text":
            bits.append(f"{self.font_pt:g} pt")
        bits.append(col.name_of(self.color))
        return ", ".join(bits)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "CoverElement":
        data = data or {}
        return cls(
            kind=_text(data.get("kind"), "text"),
            label=_text(data.get("label")),
            text=_text(data.get("text")),
            anchor=_text(data.get("anchor"), "front"),
            x_mm=_num(data.get("x_mm"), 0),
            y_mm=_num(data.get("y_mm"), 0),
            w_mm=_num(data.get("w_mm"), 60),
            h_mm=_num(data.get("h_mm"), 20),
            font_pt=_num(data.get("font_pt"), 12),
            font_key=_text(data.get("font_key")),
            bold=_bool(data.get("bold"), False),
            color=data.get("color") or col.make_color("Black"),
            align=_text(data.get("align"), "center"),
            valign=_text(data.get("valign"), "middle"),
            rotation=int(_num(data.get("rotation"), 0)),
            visible=_bool(data.get("visible"), True),
            image_path=_text(data.get("image_path")),
            crop_left_pct=_num(data.get("crop_left_pct"), 0),
            crop_top_pct=_num(data.get("crop_top_pct"), 0),
            crop_w_pct=_num(data.get("crop_w_pct"), 100),
            crop_h_pct=_num(data.get("crop_h_pct"), 100),
            brightness=_num(data.get("brightness"), 0),
            contrast=_num(data.get("contrast"), 0),
            saturation=_num(data.get("saturation"), 0),
            greyscale=_bool(data.get("greyscale"), False),
            blur_mm=_num(data.get("blur_mm"), 0),
            overlay_color=data.get("overlay_color"),
            overlay_pct=_num(data.get("overlay_pct"), 0),
            bg_color=data.get("bg_color"),
            bg_tolerance=_num(data.get("bg_tolerance"), 0),
            edge_fade_pct=_num(data.get("edge_fade_pct"), 0),
            shape=_text(data.get("shape"), "rectangle"),
            line_width_mm=_num(data.get("line_width_mm"), 1),
            letter_spacing_pt=_num(data.get("letter_spacing_pt"), 0),
            line_spacing_pct=_num(data.get("line_spacing_pct"), 125),
            outline_color=data.get("outline_color"),
            outline_width_mm=_num(data.get("outline_width_mm"), 0),
            shadow_color=data.get("shadow_color"),
            shadow_x_mm=_num(data.get("shadow_x_mm"), 1),
            shadow_y_mm=_num(data.get("shadow_y_mm"), 1),
        )


@dataclass
class CoverSettings:
    """How the full-wrap cover is built."""

    bleed_mm: float = calc.BLEED_MM
    spine_override_mm: Optional[float] = None
    background: dict = field(default_factory=lambda: col.make_color("Cream"))
    spine_mode: str = "auto"
    spine_title: str = ""
    spine_author: str = ""
    spine_font_pt: float = 12.0
    spine_direction: str = "top-to-bottom"   # or "bottom-to-top"
    spine_color: dict = field(default_factory=lambda: col.make_color("Black"))
    show_barcode: bool = True
    barcode_x_mm: float = 0.0
    barcode_y_mm: float = 0.0
    front_image_path: str = ""
    font_family: str = "noto_serif"
    preset: str = "Classic centre"
    export_guides: bool = True
    elements: list[CoverElement] = field(default_factory=list)
    # Freehand brush strokes: each one a colour, a width in millimetres, whether
    # it is an eraser, and the points it went through, in millimetres on the
    # whole wrap. They sit on top of everything else.
    strokes: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["elements"] = [e.to_dict() for e in self.elements]
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "CoverSettings":
        data = data or {}
        base = cls()
        settings = cls(
            bleed_mm=_num(data.get("bleed_mm"), base.bleed_mm),
            spine_override_mm=(None if data.get("spine_override_mm") in (None, "")
                               else _num(data.get("spine_override_mm"), 0)),
            background=data.get("background") or col.make_color("Cream"),
            spine_mode=_text(data.get("spine_mode"), "auto"),
            spine_title=_text(data.get("spine_title")),
            spine_author=_text(data.get("spine_author")),
            spine_font_pt=_num(data.get("spine_font_pt"), 12),
            spine_direction=_text(data.get("spine_direction"), "top-to-bottom"),
            spine_color=data.get("spine_color") or col.make_color("Black"),
            show_barcode=_bool(data.get("show_barcode"), True),
            barcode_x_mm=_num(data.get("barcode_x_mm"), 0),
            barcode_y_mm=_num(data.get("barcode_y_mm"), 0),
            front_image_path=_text(data.get("front_image_path")),
            font_family=_font_key(data.get("font_family")),
            preset=_text(data.get("preset"), "Classic centre"),
            export_guides=_bool(data.get("export_guides"), True),
            elements=[CoverElement.from_dict(e)
                      for e in (data.get("elements") or [])],
            strokes=list(data.get("strokes") or []),
        )
        if settings.spine_mode not in SPINE_MODES:
            settings.spine_mode = "auto"
        if settings.spine_direction not in ("top-to-bottom", "bottom-to-top"):
            settings.spine_direction = "top-to-bottom"
        for element in settings.elements:
            if element.anchor not in ("front", "back", "spine", "canvas"):
                element.anchor = "front"
        return settings


SAMPLE_CHAPTER = (
    "हा नमुना मजकूर आहे. तुमचं खरं पुस्तक लिहायला सुरुवात करताना हा भाग "
    "काढून टाका.\n\n"
    "मराठी मजकूर जोडाक्षरांसह व्यवस्थित छापता आला पाहिजे: क्ष, त्र, ज्ञ, "
    "श्री, द्वितीया. मात्रा आणि वेलांटी जागच्या जागी बसल्या पाहिजेत: "
    "कॅ, कॉ, कु, कू, कि, की.\n\n"
    "प्रत्येक परिच्छेद पानाच्या उजव्या कडेला सरळ रेषेत संपतो. पान क्रमांक "
    "प्रत्येक पानाच्या खाली येतो."
)

SAMPLE_POEM = (
    "शब्द माझे ओळींत मावत नाहीत,\n"
    "अर्थ मात्र सगळ्यांना कळतो.\n"
    "काळ्या अक्षरांत पांढरं जग दिसतं,\n"
    "आणि वाचणारा एकटाच हसतो."
)


def default_sections() -> list[Section]:
    return [
        Section(kind="title", heading="", body=""),
        Section(kind="copyright", heading="", body=""),
        Section(kind="dedication", heading="समर्पण", body="", include_in_toc=False),
        Section(kind="preface", heading="प्रस्तावना", body=""),
        Section(kind="toc", heading="अनुक्रमणिका", body="", include_in_toc=False),
        Section(kind="chapter", heading="अध्याय १", body=SAMPLE_CHAPTER),
        Section(kind="poem", heading="कविता", body=SAMPLE_POEM),
    ]


def autosave_path() -> Path:
    base = os.environ.get("APPDATA")
    if base:
        folder = Path(base) / "NaynitBookStudio"
    else:
        folder = Path.home() / ".naynit-book-studio"
    return folder / "autosave.json"


class Project:
    """A whole book project."""

    def __init__(self, details: Optional[BookDetails] = None,
                 interior: Optional[InteriorSettings] = None,
                 cover: Optional[CoverSettings] = None,
                 sections: Optional[list[Section]] = None,
                 measured_pages: int = 0,
                 notes: str = "",
                 book_id: str = "",
                 book_name: str = ""):
        self.details = details or BookDetails()
        self.interior = interior or InteriorSettings()
        self.cover = cover or CoverSettings()
        self.sections = sections if sections is not None else default_sections()
        self.measured_pages = int(measured_pages or 0)
        self.notes = notes or ""
        self.book_id = book_id or ""
        self.book_name = book_name or ""

    # -- construction -------------------------------------------------------
    @classmethod
    def default(cls) -> "Project":
        project = cls()
        project.cover.elements = build_preset("Classic centre", project)
        return project

    @classmethod
    def from_dict(cls, data: dict) -> "Project":
        data = data or {}
        project = cls(
            details=BookDetails.from_dict(data.get("details") or {}),
            interior=InteriorSettings.from_dict(data.get("interior") or {}),
            cover=CoverSettings.from_dict(data.get("cover") or {}),
            sections=[Section.from_dict(s) for s in (data.get("sections") or [])],
            measured_pages=int(_num(data.get("measured_pages"), 0)),
            notes=_text(data.get("notes")),
            book_id=_text(data.get("id")),
            book_name=_text(data.get("name")),
        )
        if not project.sections:
            project.sections = default_sections()
        if not project.cover.elements:
            project.cover.elements = build_preset(project.cover.preset, project)
        return project

    def to_dict(self) -> dict:
        return {
            "schema": SCHEMA_VERSION,
            "app": "Naynit Book Studio",
            "id": self.book_id,
            "name": self.book_name,
            "details": self.details.to_dict(),
            "interior": self.interior.to_dict(),
            "cover": self.cover.to_dict(),
            "sections": [s.to_dict() for s in self.sections],
            "measured_pages": self.measured_pages,
            "notes": self.notes,
        }

    # -- persistence --------------------------------------------------------
    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(self.to_dict(), handle, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        return path

    @classmethod
    def load(cls, path: str | Path) -> "Project":
        with open(path, "r", encoding="utf-8") as handle:
            return cls.from_dict(json.load(handle))

    def autosave(self) -> Optional[Path]:
        try:
            path = autosave_path()
            self.save(path)
            return path
        except OSError:
            return None

    @classmethod
    def load_autosave(cls) -> Optional["Project"]:
        path = autosave_path()
        if not path.exists():
            return None
        try:
            return cls.load(path)
        except (OSError, ValueError):
            return None

    # -- derived numbers ----------------------------------------------------
    def trim_mm(self) -> tuple[float, float]:
        return self.interior.trim_mm()

    def calculated_spine_mm(self) -> float:
        paper = self.interior.paper()
        return calc.spine_width_mm(self.measured_pages, self.interior.gsm,
                                   paper.bulk)

    def spine_mm(self) -> float:
        override = self.cover.spine_override_mm
        if override is not None and override > 0:
            return round(float(override), 2)
        return self.calculated_spine_mm()

    def spine_source(self) -> str:
        override = self.cover.spine_override_mm
        if override is not None and override > 0:
            return "manual override from the press"
        if self.measured_pages <= 0:
            return "not known yet: no pages counted"
        paper = self.interior.paper()
        working = calc.spine_working(self.measured_pages, self.interior.gsm,
                                     paper.bulk)
        return (f"worked out from {working['pages']} pages: "
                f"{working['sheets']} sheets of {self.interior.paper_name} at "
                f"{self.interior.gsm} gsm, each {working['caliper_mm']:.3f} mm "
                f"thick, which is {working['boards_mm']:.2f} mm of paper plus "
                f"{working['glue_mm']:.1f} mm for the glue")

    def geometry(self) -> calc.CoverGeometry:
        width, height = self.trim_mm()
        return calc.cover_geometry(width, height, self.spine_mm(),
                                   self.cover.bleed_mm)

    def text_block(self) -> calc.TextBlock:
        width, height = self.trim_mm()
        return calc.text_block(
            width, height, self.interior.top_margin_mm,
            self.interior.bottom_margin_mm, self.interior.outer_margin_mm,
            self.interior.gutter_extra_mm)

    def book_title(self) -> str:
        return self.details.title.strip() or "Untitled book"

    def suggested_stem(self) -> str:
        """A file name Windows will accept, made from the book title.

        A title may carry a colon, a question mark or a slash; those are not
        allowed in a Windows file name, so they become dashes. Reserved device
        names and trailing dots or spaces are avoided too.
        """
        title = self.book_title()
        for bad in '\\/:*?"<>|':
            title = title.replace(bad, "-")
        title = "".join(ch for ch in title if ord(ch) >= 32)
        stem = " ".join(title.split()).strip(" .")[:60].strip(" .")
        if not stem:
            return "book"
        if stem.upper() in {"CON", "PRN", "AUX", "NUL"} or (
                stem.upper()[:4] in {"COM1", "COM2", "COM3", "COM4", "COM5",
                                     "COM6", "COM7", "COM8", "COM9", "LPT1",
                                     "LPT2", "LPT3", "LPT4", "LPT5", "LPT6",
                                     "LPT7", "LPT8", "LPT9"}):
            stem += " book"
        return stem


# ---------------------------------------------------------------------------
# Cover presets
# ---------------------------------------------------------------------------

PRESETS: list[str] = ["Classic centre", "Modern split", "Full image", "Blank"]


def build_preset(name: str, project: "Project") -> list[CoverElement]:
    """Return the cover elements for a named preset, placed for this book.

    Offsets are measured from the left edge of the element's own zone (front
    cover, back cover, spine), so the front cover text follows the spine when
    the page count changes.
    """
    details = project.details
    title = details.title.strip() or "पुस्तकाचं नाव"
    author = details.author.strip() or "लेखकाचं नाव"
    trim_w, trim_h = project.trim_mm()
    inner = 12.0

    def text(label, body, zone, x, y, w, h, size, color_name,
             bold=False, align="center", valign="middle") -> CoverElement:
        return CoverElement(
            kind="text", label=label, text=body, anchor=zone,
            x_mm=round(x, 2), y_mm=round(y, 2), w_mm=round(w, 2),
            h_mm=round(h, 2), font_pt=size, bold=bold,
            color=col.make_color(color_name), align=align, valign=valign)

    def panel(label, zone, x, y, w, h, color_name) -> CoverElement:
        return CoverElement(
            kind="panel", label=label, anchor=zone, x_mm=round(x, 2),
            y_mm=round(y, 2), w_mm=round(w, 2), h_mm=round(h, 2),
            color=col.make_color(color_name))

    elements: list[CoverElement] = []
    bleed = project.cover.bleed_mm

    if name == "Classic centre":
        elements.append(text("Front title", title, "front", inner, bleed + 40,
                             trim_w - inner * 2, 30, 30, "Maroon", bold=True))
        elements.append(text("Front subtitle", details.subtitle, "front",
                             inner, bleed + 75, trim_w - inner * 2, 18, 14,
                             "Black"))
        elements.append(text("Front author", author, "front", inner,
                             bleed + trim_h - 60, trim_w - inner * 2, 14, 16,
                             "Black", bold=True))
        elements.append(text("Front publisher", details.publisher, "front",
                             inner, bleed + trim_h - 35, trim_w - inner * 2,
                             10, 10, "Dark Grey"))
        elements.append(text("Back blurb", details.blurb, "back", inner,
                             bleed + 25, trim_w - inner * 2, 90, 11, "Black",
                             align="left", valign="top"))
        elements.append(text("Back author bio", details.author_bio, "back",
                             inner, bleed + 125, trim_w - inner * 2, 45, 9,
                             "Dark Grey", align="left", valign="top"))

    elif name == "Modern split":
        elements.append(panel("Front top band", "front", 0, bleed, trim_w,
                              trim_h * 0.45, "Navy Blue"))
        elements.append(text("Front title", title, "front", inner, bleed + 20,
                             trim_w - inner * 2, 40, 28, "White", bold=True))
        elements.append(text("Front subtitle", details.subtitle, "front",
                             inner, bleed + trim_h * 0.45 - 25,
                             trim_w - inner * 2, 14, 13, "White"))
        elements.append(text("Front author", author, "front", inner,
                             bleed + trim_h - 40, trim_w - inner * 2, 14, 18,
                             "Navy Blue", bold=True))
        elements.append(text("Back blurb", details.blurb, "back", inner,
                             bleed + 30, trim_w - inner * 2, 100, 11, "Black",
                             align="left", valign="top"))
        elements.append(text("Back author bio", details.author_bio, "back",
                             inner, bleed + 135, trim_w - inner * 2, 40, 9,
                             "Dark Grey", align="left", valign="top"))

    elif name == "Full image":
        elements.append(CoverElement(
            kind="image", label="Front cover image", anchor="front", x_mm=0.0,
            y_mm=bleed, w_mm=trim_w, h_mm=trim_h))
        elements.append(panel("Title band", "front", 0,
                              bleed + trim_h * 0.68, trim_w,
                              trim_h * 0.22, "White"))
        elements.append(text("Front title", title, "front", inner,
                             bleed + trim_h * 0.69, trim_w - inner * 2, 24, 24,
                             "Black", bold=True))
        elements.append(text("Front author", author, "front", inner,
                             bleed + trim_h * 0.84, trim_w - inner * 2, 12, 14,
                             "Black"))
        elements.append(text("Back blurb", details.blurb, "back", inner,
                             bleed + 25, trim_w - inner * 2, 110, 11, "Black",
                             align="left", valign="top"))

    return elements
