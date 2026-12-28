"""
fonts.py -- find and register the Devanagari fonts used for PDF output.

The app ships Noto Serif Devanagari and Noto Sans Devanagari (SIL Open Font
Licence, free to redistribute). If they are ever missing, Windows' own Nirmala
UI and Mangal are used instead so the app still works.
"""

from __future__ import annotations

import sys
from pathlib import Path

FONT_FILES: dict[str, dict[str, str]] = {
    "serif": {
        "": "NotoSerifDevanagari-Regular.ttf",
        "B": "NotoSerifDevanagari-Bold.ttf",
    },
    "sans": {
        "": "NotoSansDevanagari-Regular.ttf",
        "B": "NotoSansDevanagari-Bold.ttf",
    },
}

WINDOWS_FALLBACKS: dict[str, dict[str, list[str]]] = {
    "serif": {
        "": [r"C:\Windows\Fonts\Mangal.ttf", r"C:\Windows\Fonts\Nirmala.ttf"],
        "B": [r"C:\Windows\Fonts\MangalB.ttf", r"C:\Windows\Fonts\NirmalaB.ttf"],
    },
    "sans": {
        "": [r"C:\Windows\Fonts\Nirmala.ttf", r"C:\Windows\Fonts\Mangal.ttf"],
        "B": [r"C:\Windows\Fonts\NirmalaB.ttf", r"C:\Windows\Fonts\MangalB.ttf"],
    },
}

FAMILY_LABELS = {
    "serif": "Noto Serif Devanagari",
    "sans": "Noto Sans Devanagari",
}


def asset_dir() -> Path:
    """Where the bundled fonts live, both in development and in the .exe."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS")) / "assets" / "fonts"
    return Path(__file__).resolve().parent / "assets" / "fonts"


def font_path(family_key: str, style: str = "") -> Path | None:
    """Path to one font file, bundled copy first, Windows system font second."""
    family_key = family_key if family_key in FONT_FILES else "serif"
    style = style if style in FONT_FILES[family_key] else ""
    bundled = asset_dir() / FONT_FILES[family_key][style]
    if bundled.exists():
        return bundled
    for candidate in WINDOWS_FALLBACKS.get(family_key, {}).get(style, []):
        path = Path(candidate)
        if path.exists():
            return path
    # A bold file missing but regular present: reuse the regular face.
    if style == "B":
        return font_path(family_key, "")
    return None


def missing_fonts() -> list[str]:
    """Files the app expected to find and did not."""
    missing = []
    for family_key, styles in FONT_FILES.items():
        for style, filename in styles.items():
            if font_path(family_key, style) is None:
                missing.append(filename)
    return missing


def register(pdf, body_family: str = "serif") -> dict[str, str]:
    """Register the book fonts on an FPDF document.

    Returns a small report: which family each role ended up using, so the app
    can tell the user if it fell back to a Windows font.
    """
    used: dict[str, str] = {}
    mapping = {"BookBody": body_family, "BookHead": "sans"}
    for role, family_key in mapping.items():
        regular = font_path(family_key, "")
        bold = font_path(family_key, "B") or regular
        if regular is None:
            used[role] = "none"
            continue
        pdf.add_font(role, "", str(regular))
        pdf.add_font(role, "B", str(bold))
        used[role] = str(regular.name)
    return used


def describe() -> str:
    """One line about which files the PDF will embed."""
    parts = []
    for family_key in ("serif", "sans"):
        path = font_path(family_key, "")
        parts.append(f"{FAMILY_LABELS[family_key]}: "
                     f"{path.name if path else 'not found'}")
    return "; ".join(parts)
