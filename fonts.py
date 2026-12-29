"""fonts.py -- the font set: what the book and the cover can be set in.

Every family here is open-licensed (SIL Open Font License) and its licence file
travels beside it in assets/fonts/licences, so it can be embedded in the PDF and
carried inside the .exe. The licence of each is checked by the build, not by
memory.

Each family says which languages it can actually set and what it looks like, so
the font can be chosen by ear: the picker speaks the name and then the
description.
"""

from __future__ import annotations

import sys
from pathlib import Path

FAMILIES: dict[str, dict] = {
    "noto_serif": {
        "name": "Noto Serif Devanagari",
        "regular": "NotoSerifDevanagari-Regular.ttf",
        "bold": "NotoSerifDevanagari-Bold.ttf",
        "languages": ("Marathi", "Hindi"),
        "description": "The safe default: a book serif with even strokes, made "
                       "for long passages in Devanagari.",
    },
    "noto_sans": {
        "name": "Noto Sans Devanagari",
        "regular": "NotoSansDevanagari-Regular.ttf",
        "bold": "NotoSansDevanagari-Bold.ttf",
        "languages": ("Marathi", "Hindi"),
        "description": "A clean sans with no serifs: plainer, more modern, "
                       "easier on a screen than on paper.",
    },
    "tiro": {
        "name": "Tiro Devanagari",
        "regular": "TiroDevanagariMarathi-Regular.ttf",
        "bold": "",
        "languages": ("Marathi", "Hindi"),
        "description": "A traditional book serif with gentle thick and thin "
                       "strokes; the most book-like face of the set.",
    },
    "mukta": {
        "name": "Mukta",
        "regular": "Mukta-Regular.ttf",
        "bold": "Mukta-Bold.ttf",
        "languages": ("Marathi", "Hindi"),
        "description": "A light, open sans; the page looks airy and the letters "
                       "have wide counters.",
    },
    "rozha": {
        "name": "Rozha One",
        "regular": "RozhaOne-Regular.ttf",
        "bold": "",
        "languages": ("Marathi", "Hindi"),
        "description": "Very heavy and bold. A display face for a title or a "
                       "cover; too heavy to read a chapter in.",
    },
    "kalam": {
        "name": "Kalam",
        "regular": "Kalam-Regular.ttf",
        "bold": "Kalam-Bold.ttf",
        "languages": ("Marathi", "Hindi"),
        "description": "Handwriting, informal, like a letter from a friend. "
                       "Good for a dedication, not for a chapter.",
    },
    "yatra": {
        "name": "Yatra One",
        "regular": "YatraOne-Regular.ttf",
        "bold": "",
        "languages": ("Marathi", "Hindi"),
        "description": "A bold brushy display face with strong thick and thin. "
                       "For a cover title, not for reading.",
    },
    "ebgaramond": {
        "name": "EB Garamond",
        "regular": "EBGaramond-Regular.ttf",
        "bold": "EBGaramond-Bold.ttf",
        "languages": ("English",),
        "description": "An old-style English serif, small and elegant. English "
                       "only: Marathi and Hindi would fall back to Noto Serif.",
    },
    "lora": {
        "name": "Lora",
        "regular": "Lora-Regular.ttf",
        "bold": "Lora-Bold.ttf",
        "languages": ("English",),
        "description": "A contemporary English serif with brushed curves. "
                       "English only: Marathi and Hindi would fall back.",
    },
    "sourceserif": {
        "name": "Source Serif",
        "regular": "SourceSerif-Regular.ttf",
        "bold": "SourceSerif-Bold.ttf",
        "languages": ("English",),
        "description": "A sturdy English serif that holds up in print and on "
                       "screen. English only.",
    },
}

# The two families the program started with, kept as the default choices.
DEFAULT_BODY = "noto_serif"
DEFAULT_HEADING = "noto_sans"
DEFAULT_COVER = "noto_serif"

WINDOWS_FALLBACKS: dict[str, list[str]] = {
    "": [r"C:\Windows\Fonts\Mangal.ttf", r"C:\Windows\Fonts\Nirmala.ttf"],
    "B": [r"C:\Windows\Fonts\MangalB.ttf", r"C:\Windows\Fonts\NirmalaB.ttf"],
}


def asset_dir() -> Path:
    """Where the bundled fonts live, both in development and in the .exe."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS")) / "assets" / "fonts"
    return Path(__file__).resolve().parent / "assets" / "fonts"


def keys() -> list[str]:
    return list(FAMILIES)


def family_name(key: str) -> str:
    return FAMILIES.get(key, FAMILIES[DEFAULT_BODY])["name"]


def family_description(key: str) -> str:
    return FAMILIES.get(key, FAMILIES[DEFAULT_BODY])["description"]


def family_languages(key: str) -> tuple[str, ...]:
    return tuple(FAMILIES.get(key, FAMILIES[DEFAULT_BODY])["languages"])


def covers_devanagari(key: str) -> bool:
    return "Marathi" in family_languages(key)


def font_path(key: str, style: str = "") -> Path | None:
    """Path to one font file, bundled copy first, Windows system font second."""
    family = FAMILIES.get(key)
    if family is None:
        family = FAMILIES[DEFAULT_BODY]
    filename = family["bold"] if style == "B" else family["regular"]
    if filename:
        bundled = asset_dir() / filename
        if bundled.exists():
            return bundled
    if not covers_devanagari(key):
        # An English face has no Devanagari at all; the fallback below would be
        # wrong for it, so the regular file is the only answer.
        regular = family["regular"]
        candidate = asset_dir() / regular if regular else None
        return candidate if candidate and candidate.exists() else None
    for candidate in WINDOWS_FALLBACKS.get(style, []) + WINDOWS_FALLBACKS[""]:
        path = Path(candidate)
        if path.exists():
            return path
    if style == "B":
        return font_path(key, "")
    return None


def missing_fonts() -> list[str]:
    """Files the app expected to find and did not."""
    missing = []
    for key, family in FAMILIES.items():
        for style, field in (("", "regular"), ("B", "bold")):
            filename = family[field]
            if not filename:
                continue
            if not (asset_dir() / filename).exists():
                missing.append(filename)
    return missing


def describe() -> str:
    """One line about the fonts the PDF will embed."""
    return (f"Body {family_name(DEFAULT_BODY)}; "
            f"{len(FAMILIES)} families available")


def describe_choice(key: str) -> str:
    """What the picker says when a family is chosen."""
    languages = ", ".join(family_languages(key))
    return (f"{family_name(key)}. {family_description(key)} "
            f"Sets {languages}.")


# The two safety faces at the back of every stack. Whichever family is chosen,
# a Devanagari face and a Latin face sit behind it so mixed text never leaves a
# gap: an English word inside a Marathi sentence, or Devanagari inside an
# English book, is caught by the next family in the chain.
FALLBACK_DEVANAGARI = "noto_serif"
FALLBACK_LATIN = "ebgaramond"


def _url(path) -> str:
    return Path(path).resolve().as_uri() if path else ""


def face_css(family_label: str, key: str) -> str:
    """@font-face rules for one family, regular and bold, for a CSS label."""
    regular = _url(font_path(key, ""))
    bold = _url(font_path(key, "B") or font_path(key, ""))
    if not regular:
        return ""
    rules = [f'@font-face {{ font-family: "{family_label}"; font-weight: normal;'
             f' src: url("{regular}"); }}']
    if bold:
        rules.append(f'@font-face {{ font-family: "{family_label}"; font-weight: bold;'
                     f' src: url("{bold}"); }}')
    return "\n".join(rules)


def stack(key: str, prefix: str = "Chosen") -> str:
    """A CSS font-family chain for one role: chosen family, then the fallbacks."""
    chain = [f'"{prefix}"']
    if key != FALLBACK_DEVANAGARI:
        chain.append(f'"{prefix}Dev"')
    if key != FALLBACK_LATIN:
        chain.append(f'"{prefix}Latin"')
    return ", ".join(chain)


def stack_css(key: str, prefix: str = "Chosen") -> str:
    """All @font-face rules a stack needs: chosen family plus both fallbacks."""
    parts = [face_css(prefix, key)]
    if key != FALLBACK_DEVANAGARI:
        parts.append(face_css(f"{prefix}Dev", FALLBACK_DEVANAGARI))
    if key != FALLBACK_LATIN:
        parts.append(face_css(f"{prefix}Latin", FALLBACK_LATIN))
    return "\n".join(p for p in parts if p)
