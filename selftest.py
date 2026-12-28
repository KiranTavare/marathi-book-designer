"""
selftest.py -- build a sample book and check the two PDFs it produces.

Run it from the project folder:

    python selftest.py

or from the built program, which is how the Windows build is checked before it
is published:

    "Marathi Book Designer.exe" --selftest <folder>

It writes "sample interior.pdf" and "sample cover.pdf" into the folder (the
current folder by default) and exits with code 0 only if the interior came out
with pages, the cover came out as wide as a wrap, and both files are CMYK.
"""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

import colors as col
import pdf_engine
import project as proj


def sample_project() -> proj.Project:
    project = proj.Project.default()
    details = project.details
    details.title = "कलम फिरंदाज"
    details.subtitle = "निबंध आणि कविता"
    details.author = "किरण तवरे"
    details.publisher = "स्वतःचं प्रकाशन"
    details.place = "पुणे"
    details.year = "२०२६"
    details.isbn = "978-93-00000-0-0"
    details.price = "२५० रुपये"
    details.blurb = (
        "ह्या पुस्तकात मराठी निबंध आणि कविता आहेत. जोडाक्षरे, मात्रा आणि "
        "वेलांटी व्यवस्थित छापली जातील याची खात्री ह्या नमुन्यातून करता येईल.")
    details.author_bio = ("किरण तवरे हे मराठी लेखक आहेत. हा त्यांचा पहिला "
                          "काव्यसंग्रह आहे.")
    details.preface = ("हा माझा पहिला प्रयत्न आहे. वाचकांनी प्रेमाने "
                       "स्वीकारावा अशी इच्छा आहे.")
    project.interior.body_size_pt = 11
    project.interior.leading_pt = 17

    # Enough chapters that the sample looks like a real book.
    sections = [section for section in project.sections
                if section.kind in ("title", "copyright", "dedication",
                                    "preface", "toc")]
    for chapter in range(1, 23):
        sections.append(proj.Section(
            kind="chapter", heading=f"अध्याय {chapter}",
            body="\n\n".join([proj.SAMPLE_CHAPTER] * 8)))
    sections.append(proj.Section(kind="poem", heading="कविता",
                                 body=proj.SAMPLE_POEM))
    project.sections = sections
    project.cover.spine_override_mm = None
    project.measured_pages = 0
    project.cover.elements = proj.build_preset("Classic centre", project)
    return project


def run(folder: str | Path = ".", quiet: bool = False) -> int:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []

    def say(message: str) -> None:
        lines.append(str(message))
        if not quiet:
            print(message)

    project = sample_project()
    interior_path = folder / "sample interior.pdf"
    cover_path = folder / "sample cover.pdf"
    guides_path = folder / "sample cover guides.pdf"

    problems: list[str] = []
    try:
        interior, interior_check = pdf_engine.export_interior(
            project, interior_path, report=say)
        cover, cover_check = pdf_engine.export_cover(
            project, cover_path, guides_path, report=say)
    except Exception as error:
        traceback.print_exc()
        say(f"FAIL: the export raised {type(error).__name__}: {error}")
        _write_result(folder, lines, ok=False)
        return 2

    say(f"Interior: {interior.pages} pages, "
        f"{interior_check.width_mm:.1f} by {interior_check.height_mm:.1f} mm, "
        f"CMYK operations {interior_check.cmyk_ops}, "
        f"RGB operations {interior_check.rgb_ops}")
    say(f"Cover: {cover.width_mm:.1f} by {cover.height_mm:.1f} mm, "
        f"spine {cover.spine_mm:.2f} mm, "
        f"CMYK operations {cover_check.cmyk_ops}, "
        f"RGB operations {cover_check.rgb_ops}")
    for warning in interior.warnings + cover.warnings:
        say("note: " + warning)

    if interior.pages < 2:
        problems.append("the interior has too few pages")
    if interior_check.rgb_ops:
        problems.append("the interior contains RGB colour")
    if cover_check.rgb_ops:
        problems.append("the cover contains RGB colour")
    if cover.width_mm <= 148:
        problems.append("the cover is not a full wrap")
    if not guides_path.exists():
        problems.append("the guides copy was not written")

    if problems:
        say("FAIL: " + "; ".join(problems))
        _write_result(folder, lines, ok=False)
        return 1
    say("PASS: both PDFs were written, are CMYK, and the cover is a wrap.")
    _write_result(folder, lines, ok=True)
    return 0


def _write_result(folder: Path, lines: list[str], ok: bool) -> None:
    """A windowed .exe has nowhere to print, so the result is also a file."""
    try:
        (folder / "selftest result.txt").write_text(
            ("PASS" if ok else "FAIL") + "\n\n" + "\n".join(lines) + "\n",
            encoding="utf-8")
    except OSError:
        pass


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "."
    sys.exit(run(target))
