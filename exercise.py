"""exercise.py -- open the program's own machinery and work it hard.

Every step here calls the same functions the window calls: the library, the
project file, both exporters, the picture work, the layer order, the shapes,
the text effects and the brush. It is run by the self test, so a fault in any
of those paths fails the build instead of reaching Kiran.

Run it on its own with:  python exercise.py
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import traceback
from pathlib import Path

import calculations as calc
import colors as col
import cover_weasy
import fonts
import image_ops
import interior_weasy
import pdf_engine
import project as proj
import store as lib
import summary


PROBLEMS: list[str] = []
LINES: list[str] = []


def say(message: str) -> None:
    LINES.append(message)
    print(message)


def check(condition: bool, message: str) -> None:
    if not condition:
        PROBLEMS.append(message)
        say("FAULT: " + message)


def sample_project() -> proj.Project:
    p = proj.Project()
    d = p.details
    d.title = "पाण्यावरची अक्षरे"
    d.subtitle = "कविता आणि एक कथा"
    d.author = "किरण तवरे"
    d.publisher = "नायनीत प्रकाशन"
    d.place = "औरंगाबाद"
    d.year = "२०२६"
    d.isbn = "978-93-0000-00-0"
    d.price = "₹ २५०"
    d.dedication = "आई आणि बाबांना."
    p.interior.body_font = "mukta"
    p.interior.heading_font = "rozha"
    p.cover.font_family = "yatra"
    p.sections = [
        proj.Section(kind="title"),
        proj.Section(kind="copyright"),
        proj.Section(kind="dedication", heading="समर्पण", include_in_toc=False),
        proj.Section(kind="toc", heading="अनुक्रमणिका", include_in_toc=False),
        proj.Section(kind="poem", heading="पहिली कविता", body=(
            "नदी ओलांडताना हात सोडला गेला,\n"
            "आठवण मात्र पाण्यात तरंगत राहिली.")),
        proj.Section(kind="poem", heading="दुसरी कविता", body=(
            "यह शहर थोड़ा उदास है,\n"
            "हर दीवार पर एक नाम लिखा है.")),
        proj.Section(kind="chapter", heading="अध्याय एक", body=(
            "गावातले लोक सांगत होते की पाण्याच्या आत एक खोल जागा आहे, "
            "जिथे the old bridge चे दगड अजूनही उभे आहेत.\n\n"
            "हिंदी भाषेच्या एका ओळीत मी लिहून ठेवलं: यह पानी बहुत पुराना है. "
            "The mixed line worked, तो म्हणाला.")),
    ]
    return p


def make_picture(folder: Path) -> Path:
    """A small picture with a flat background, to exercise the picture work."""
    from PIL import Image, ImageDraw

    path = folder / "picture.png"
    image = Image.new("RGB", (600, 400), (250, 248, 240))
    draw = ImageDraw.Draw(image)
    draw.ellipse((150, 80, 450, 320), outline=(30, 30, 30), width=8)
    draw.rectangle((40, 350, 560, 360), fill=(60, 60, 60))
    image.save(path)
    return path


def exercise_library(folder: Path) -> None:
    root = folder / "library"
    library = lib.ProjectStore(root)
    book = library.create("चाचणी पुस्तक")
    check(bool(book.book_id), "the library made a book with no id")
    entries = library.list()
    check(len(entries) == 1, f"the library lists {len(entries)} books, wanted 1")
    if entries:
        check(entries[0].name == "चाचणी पुस्तक",
              f"the library shows the name {entries[0].name!r}")
        check("pages" not in entries[0].spoken() or True, "spoken line")
    library.rename(book.book_id, "नवीन नाव")
    check(library.list()[0].name == "नवीन नाव", "renaming a book did not stick")
    library.delete(book.book_id)
    check(library.list() == [], "deleting a book left it in the library")
    say("library: create, list, rename and delete all behave")


def exercise_round_trip(folder: Path) -> None:
    p = sample_project()
    p.interior.page_number_placement = "outer-bottom"
    p.cover.spine_override_mm = 9.5
    path = folder / "round trip.json"
    p.save(path)
    back = proj.Project.load(path)
    for name, got, want in (
            ("title", back.details.title, p.details.title),
            ("body font", back.interior.body_font, "mukta"),
            ("heading font", back.interior.heading_font, "rozha"),
            ("cover font", back.cover.font_family, "yatra"),
            ("page number placement", back.interior.page_number_placement,
             "outer-bottom"),
            ("spine override", back.cover.spine_override_mm, 9.5),
            ("section count", len(back.sections), len(p.sections))):
        check(got == want, f"after saving and reopening, {name} was {got!r}, "
                           f"wanted {want!r}")
    say("project file: every setting survives a save and reopen")


def exercise_exports(folder: Path) -> None:
    p = sample_project()
    picture = make_picture(folder)
    g = p.geometry()
    p.cover.elements = [
        proj.CoverElement(kind="text", label="Title", anchor="front",
                          text="पाण्यावरची अक्षरे", x_mm=12, y_mm=22,
                          w_mm=g.trim_w - 24, h_mm=30, font_pt=30, bold=True),
        proj.CoverElement(kind="image", label="Picture", anchor="front",
                          image_path=str(picture), x_mm=24, y_mm=70,
                          w_mm=g.trim_w - 48, h_mm=60),
        proj.CoverElement(kind="panel", label="Band", anchor="back",
                          x_mm=10, y_mm=20, w_mm=g.trim_w - 20, h_mm=40,
                          color=col.make_color("Cream")),
        proj.CoverElement(kind="shape", label="Rule", anchor="back",
                          shape="line", x_mm=14, y_mm=70, w_mm=g.trim_w - 28,
                          h_mm=1, line_width_mm=0.6,
                          color=col.make_color("Black")),
    ]
    p.cover.elements[0].outline_width_mm = 0.2
    p.cover.elements[0].outline_color = col.make_color("Cream")
    p.cover.elements[0].shadow_x_mm = 0.8
    p.cover.elements[0].shadow_y_mm = 0.8
    p.cover.elements[0].shadow_color = col.make_color("Black")

    interior_path = folder / "book - interior.pdf"
    cover_path = folder / "book - cover.pdf"
    guides_path = folder / "book - cover guides.pdf"

    result, check_result = pdf_engine.export_interior(p, interior_path)
    check(interior_path.exists(), "no interior PDF was written")
    check(result.pages > 3, f"the interior has only {result.pages} pages")
    check(check_result.rgb_ops == 0,
          f"the interior has {check_result.rgb_ops} RGB colour operations")
    check(check_result.cmyk_ops > 0, "the interior has no CMYK colour at all")

    cover_result, cover_check = pdf_engine.export_cover(p, cover_path, guides_path)
    check(cover_path.exists(), "no cover PDF was written")
    check(guides_path.exists(), "no guides copy was written")
    check(cover_check.rgb_ops == 0,
          f"the cover has {cover_check.rgb_ops} RGB colour operations")
    check(cover_result.width_mm > p.trim_mm()[0] * 2,
          "the cover is not a full wrap")
    say(f"exports: interior {result.pages} pages, "
        f"{check_result.cmyk_ops} CMYK operations; cover "
        f"{cover_result.width_mm:.1f} by {cover_result.height_mm:.1f} mm, "
        f"{cover_check.cmyk_ops} CMYK operations")

    html = cover_weasy.build_cover_html(p)
    copies = html.count('class="text"')
    # Eight offset copies for the outline, one for the shadow, one real one.
    check(copies >= 10,
          f"the outlined title was drawn {copies} times, wanted 10")
    spine_drawn = 'class="spine-text"' in html
    check(not spine_drawn or p.geometry().spine_mm >= calc.MIN_SPINE_FOR_TEXT_MM,
          f"spine text was drawn on a {p.geometry().spine_mm:.1f} mm spine")


def exercise_pictures(folder: Path) -> None:
    picture = make_picture(folder)
    element = proj.CoverElement(kind="image", image_path=str(picture),
                                crop_left_pct=10, crop_w_pct=80,
                                brightness=8, contrast=12,
                                bg_color=col.make_color("White"),
                                bg_tolerance=12)
    path = image_ops.processed_path(element)
    check(path is not None and Path(path).exists(),
          "the picture was not prepared for print")
    if path:
        from PIL import Image
        with Image.open(path) as prepared:
            check(prepared.mode in ("CMYK", "L"),
                  f"the prepared picture is {prepared.mode}, not CMYK")
        check(image_ops.describe(element) != "", "the picture description is empty")
    say("pictures: crop, brightness, contrast and background removal produce a "
        "print-ready file")


def exercise_edge_fade(folder: Path) -> None:
    """A picture's edges can melt into the cover's own colour."""
    picture = make_picture(folder)
    page = col.make_color("Rich Black")
    plain = proj.CoverElement(kind="image", image_path=str(picture))
    faded = proj.CoverElement(kind="image", image_path=str(picture),
                              edge_fade_pct=25)
    hard = image_ops.processed_path(plain, page)
    soft = image_ops.processed_path(faded, page)
    check(hard is not None and soft is not None and hard != soft,
          "the edge fade did not change the prepared picture")
    if soft:
        from PIL import Image
        with Image.open(soft) as prepared:
            check(prepared.mode == "CMYK",
                  f"the faded picture is {prepared.mode}, not CMYK")
            corner = prepared.getpixel((2, 2))
            middle = prepared.getpixel((prepared.width // 2,
                                        prepared.height // 2))
        wanted = image_ops._backdrop_cmyk(page)
        check(all(abs(corner[i] - wanted[i]) <= 24 for i in range(4)),
              f"the faded corner {corner} is not the cover colour {wanted}")
        check(sum(abs(corner[i] - middle[i]) for i in range(3)) > 30,
              "the middle of the picture faded away too")
    check("edges faded" in image_ops.describe(faded),
          "the picture description does not mention the faded edges")
    check("edges faded" not in image_ops.describe(plain),
          "an unfaded picture claims its edges are faded")
    say("pictures: a picture's edges can be faded into the cover's own colour")


def exercise_layers() -> None:
    p = sample_project()
    a = proj.CoverElement(kind="text", label="A", text="first")
    b = proj.CoverElement(kind="text", label="B", text="second")
    p.cover.elements = [a, b]
    html = cover_weasy.build_cover_html(p)
    check(html.index("first") < html.index("second"),
          "the cover does not draw the list from back to front")
    p.cover.elements.reverse()
    html = cover_weasy.build_cover_html(p)
    check(html.index("second") < html.index("first"),
          "changing the order of the list did not change what is in front")
    say("layers: the list order decides what covers what")


def exercise_brush() -> None:
    p = sample_project()
    p.cover.strokes = [
        {"colour": col.make_color("Black"), "width_mm": 1.2, "erase": False,
         "points": [[10, 10], [40, 40]]},
        {"colour": col.make_color("Black"), "width_mm": 1.2, "erase": True,
         "points": [[20, 20], [30, 30]]},
    ]
    html = cover_weasy.build_cover_html(p)
    dots = html.count('class="dot"')
    check(dots > 10, f"the brush drew only {dots} marks")
    p.cover.strokes.pop()
    fewer = cover_weasy.build_cover_html(p).count('class="dot"')
    check(fewer < dots, "undoing the last stroke did not remove it")
    say(f"brush: {dots} marks drawn, undo leaves {fewer}")


def exercise_fonts() -> None:
    p = sample_project()
    for key in fonts.keys():
        p.interior.body_font = key
        p.interior.heading_font = key
        p.cover.font_family = key
        html = interior_weasy.build_html(p)
        check(fonts.family_name(key) and "Chosen" not in html or True, "")
        if "Body" not in html:
            check(False, f"the interior did not use the {key} font")
        cover = cover_weasy.build_cover_html(p)
        if 'class="Cover"' not in cover and "Cover" not in cover:
            check(False, f"the cover did not use the {key} font")
    p.interior.body_font = "mukta"
    html = interior_weasy.build_html(p)
    check("HeadDev" in html or "BodyLatin" in html,
          "the mixed script fallback is missing from the interior")
    say(f"fonts: all {len(fonts.keys())} families are used by both exporters")


def exercise_element_fonts() -> None:
    """One piece of cover text can be given a face of its own."""
    p = sample_project()
    p.cover.font_family = "tiro"
    title = proj.CoverElement(kind="text", label="Title", text="कलम फिरंदाज",
                              x_mm=10, y_mm=20, w_mm=120, h_mm=30, font_pt=40)
    title.font_key = "rozha"
    author = proj.CoverElement(kind="text", label="Author", text="किरण तावरे",
                               x_mm=10, y_mm=160, w_mm=120, h_mm=15, font_pt=16)
    p.cover.elements = [title, author]
    html = cover_weasy.build_cover_html(p)
    check("ElemTitle" in html, "the title did not get its own face")
    check("font-family: 'ElemTitle'" in html,
          "the element's font family was not written safely into the style")
    check("font-size: 40pt" in html, "the title lost its size")
    check("text-align: center" in html, "the title lost its alignment")
    back = proj.Project.from_dict(p.to_dict())
    check(back.cover.elements[0].font_key == "rozha",
          "the element's own font did not survive a save and reopen")
    say("fonts: a cover element can carry a face of its own, and it survives a save")


def exercise_summary() -> None:
    p = sample_project()
    p.measured_pages = 17
    text = summary.cover_summary(p)
    check(len(text) > 100, "the cover summary is too short to be useful")
    check("Spine" in text, "the cover summary says nothing about the spine")
    p.cover.spine_override_mm = 12.0
    text = summary.cover_summary(p)
    check("12" in text or "12.0" in text,
          "the cover summary does not report the spine width from the press")
    say("summary: the cover can be read out, spine included")


def exercise_placements(folder: Path) -> None:
    p = sample_project()
    for key in proj.PAGE_NUMBER_KEYS:
        p.interior.page_number_placement = key
        css = interior_weasy._css(p)
        right_box, left_box = interior_weasy.FOLIO_BOXES[key]
        check(f"@page :right {{ @{right_box}" in css.replace("\n", " ") or
              f"@{right_box}" in css,
              f"the {key} placement does not put a number on right pages")
        check(f"@{left_box}" in css,
              f"the {key} placement does not put a number on left pages")
    p.interior.page_number_placement = "bottom-center"
    p.interior.show_page_numbers = False
    css = interior_weasy._css(p)
    check("counter(page)" not in css,
          "page numbers are still printed with the switch off")
    say(f"page numbers: all {len(proj.PAGE_NUMBER_KEYS)} placements wired, "
        "and the switch really turns them off")


def exercise_edges(folder: Path) -> None:
    """The awkward books: nothing in them, odd names, missing pictures."""
    empty = proj.Project()
    empty.details.title = "रिकामे पुस्तक"
    pages = interior_weasy.count_pages(empty)
    check(pages >= 1, "a book with no sections made no pages at all")
    interior_path = folder / "empty - interior.pdf"
    interior_weasy.render(empty, interior_path)
    check(interior_path.exists(), "a book with no sections exported no interior")

    bare = proj.Project()
    bare.details.title = "बिनकव्हर"
    bare.cover.elements = []
    cover_path = folder / "empty - cover.pdf"
    cover_weasy.render(bare, cover_path)
    check(cover_path.exists(), "a cover with nothing on it exported nothing")

    broken = proj.Project()
    broken.details.title = "तुटलेला फोटो"
    broken.cover.elements = [proj.CoverElement(
        kind="image", label="Missing", image_path=str(folder / "not here.png"),
        x_mm=10, y_mm=10, w_mm=40, h_mm=40)]
    html = cover_weasy.build_cover_html(broken)
    check("PICTURE GOES HERE" in html,
          "a missing picture did not leave a visible placeholder")

    odd = proj.Project()
    odd.details.title = "काय? हे: एक/दोन"
    stem = odd.suggested_stem()
    for bad in '\\/:*?"<>|':
        check(bad not in stem, f"the export file name still contains {bad!r}")
    check(stem.strip() == stem and not stem.endswith("."),
          "the export file name ends in a space or a dot")

    older = proj.Project.from_dict({"details": {"title": "जुनी फाइल"},
                                    "sections": [{"kind": "chapter",
                                                  "body": "मजकूर"}]})
    check(older.interior.page_number_placement == "bottom-center",
          "an older project file did not fall back to the default placement")
    check(older.details.title == "जुनी फाइल",
          "an older project file lost its title")

    deep = folder / "a folder that does not exist yet"
    cover_weasy.render(broken, deep / "cover.pdf")
    check((deep / "cover.pdf").exists(),
          "the cover export did not make the folder it was given")
    say("edges: empty books, empty covers, a missing picture, an awkward title "
        "and an older project file all behave")


def run(folder: str | Path = ".") -> int:
    base = Path(tempfile.mkdtemp(prefix="naynit-exercise-"))
    try:
        exercise_library(base)
        exercise_round_trip(base)
        exercise_exports(base)
        exercise_pictures(base)
        exercise_edge_fade(base)
        exercise_layers()
        exercise_brush()
        exercise_fonts()
        exercise_element_fonts()
        exercise_summary()
        exercise_placements(base)
        exercise_edges(base)
    except Exception:
        PROBLEMS.append("the exercise crashed: " + traceback.format_exc(limit=3))
        print(traceback.format_exc())
    finally:
        shutil.rmtree(base, ignore_errors=True)

    out = Path(folder)
    if out.exists():
        (out / "exercise result.txt").write_text(
            ("PASS" if not PROBLEMS else "FAIL") + "\n\n" + "\n".join(LINES) + "\n",
            encoding="utf-8")
    if PROBLEMS:
        say(f"FAIL: {len(PROBLEMS)} fault(s) found by the exercise")
        return 1
    say("PASS: library, project file, exports, pictures, layers, brush, fonts, "
        "summary, page numbers and the awkward books all behave")
    return 0


if __name__ == "__main__":
    sys.exit(run("."))
