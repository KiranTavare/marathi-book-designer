"""
colors.py -- named CMYK inks for print, and the readability check.

Kiran's requirement: never show a bare hex code. Every colour in the app is
stored as CMYK percentages with a descriptive name, and read out as
"Navy Blue - C:100, M:80, Y:0, K:20".
"""

from __future__ import annotations

from dataclasses import dataclass

import calculations as calc


@dataclass(frozen=True)
class Ink:
    """One named ink mix. Values are percentages, 0 to 100."""

    name: str
    c: float
    m: float
    y: float
    k: float
    note: str = ""

    @property
    def cmyk(self) -> tuple[float, float, float, float]:
        return (self.c, self.m, self.y, self.k)

    def describe(self) -> str:
        return (f"{self.name} - C:{self.c:g}, M:{self.m:g}, "
                f"Y:{self.y:g}, K:{self.k:g}")

    def short(self) -> str:
        return self.name


PALETTE: list[Ink] = [
    Ink("Black", 0, 0, 0, 100, "Solid black text."),
    Ink("Rich Black", 60, 40, 40, 100, "Deeper black for large areas and covers."),
    Ink("White", 0, 0, 0, 0, "Paper showing through, no ink."),
    Ink("Cream", 0, 3, 10, 0, "Warm off-white background."),
    Ink("Ivory", 0, 2, 6, 0, "Very pale warm background."),
    Ink("Light Grey", 0, 0, 0, 10, "Light tint of black."),
    Ink("Mid Grey", 0, 0, 0, 50, "Mid tint of black."),
    Ink("Dark Grey", 0, 0, 0, 80, "Dark tint of black."),
    Ink("Navy Blue", 100, 80, 0, 20, "Deep blue, common on Marathi covers."),
    Ink("Royal Blue", 100, 70, 0, 0, "Bright strong blue."),
    Ink("Sky Blue", 40, 10, 0, 0, "Pale blue tint."),
    Ink("Teal", 100, 0, 30, 10, "Blue green."),
    Ink("Green", 100, 0, 100, 10, "Strong leaf green."),
    Ink("Dark Green", 100, 0, 100, 40, "Deep forest green."),
    Ink("Olive", 40, 30, 100, 20, "Muted brownish green."),
    Ink("Maroon", 20, 100, 70, 40, "Deep brownish red, traditional for classics."),
    Ink("Red", 0, 100, 100, 0, "Pure bright red."),
    Ink("Orange", 0, 60, 100, 0, "Warm orange."),
    Ink("Saffron", 0, 45, 100, 0, "Bhagwa, the saffron used for Marathi titles."),
    Ink("Gold", 20, 30, 100, 10, "Printed gold, not metallic."),
    Ink("Yellow", 0, 0, 100, 0, "Pure yellow."),
    Ink("Purple", 60, 90, 0, 10, "Deep violet."),
    Ink("Magenta", 0, 100, 0, 0, "Pure magenta."),
    Ink("Brown", 30, 60, 80, 30, "Earthy brown."),
    Ink("Pink", 0, 40, 10, 0, "Soft pink."),
]

PALETTE_BY_NAME: dict[str, Ink] = {ink.name: ink for ink in PALETTE}
PALETTE_NAMES: list[str] = [ink.name for ink in PALETTE]

NEAREST_TOLERANCE = 6.0  # percentage points, summed over the four channels


def find_ink(name: str) -> Ink | None:
    return PALETTE_BY_NAME.get(name)


def as_cmyk(color) -> tuple[float, float, float, float]:
    """Accept an Ink, a colour dict from the project file, or a 4-tuple."""
    if isinstance(color, Ink):
        return color.cmyk
    if isinstance(color, dict):
        if "cmyk" in color:
            return tuple(float(v) for v in color["cmyk"])
        return (float(color.get("c", 0)), float(color.get("m", 0)),
                float(color.get("y", 0)), float(color.get("k", 0)))
    if isinstance(color, (tuple, list)) and len(color) == 4:
        return tuple(float(v) for v in color)
    raise ValueError(f"Not a colour: {color!r}")


def as_rgb(color) -> tuple[float, float, float]:
    """A rough screen RGB (0 to 1) for a CMYK ink.

    Only the picture work needs this, to name a background colour to knock out
    and to lay a tint over a photograph. The PDF never uses it: print colours go
    in as ink percentages.
    """
    c, m, y, k = as_cmyk(color)
    return (
        max(0.0, 1.0 - min(1.0, c / 100.0 + k / 100.0)),
        max(0.0, 1.0 - min(1.0, m / 100.0 + k / 100.0)),
        max(0.0, 1.0 - min(1.0, y / 100.0 + k / 100.0)),
    )


def name_of(color) -> str:
    if isinstance(color, dict) and color.get("name"):
        return str(color["name"])
    if isinstance(color, Ink):
        return color.name
    cmyk = as_cmyk(color)
    for ink in PALETTE:
        if all(abs(a - b) < 0.01 for a, b in zip(ink.cmyk, cmyk)):
            return ink.name
    return "Custom colour"


def nearest_ink(color) -> tuple[Ink, float]:
    """Closest named ink to a custom mix, and the distance."""
    cmyk = as_cmyk(color)
    best, best_distance = PALETTE[0], 1e9
    for ink in PALETTE:
        distance = sum(abs(a - b) for a, b in zip(ink.cmyk, cmyk))
        if distance < best_distance:
            best, best_distance = ink, distance
    return best, round(best_distance, 1)


def describe(color) -> str:
    """'Navy Blue - C:100, M:80, Y:0, K:20', with a nearest-name hint for
    colours that are not in the palette."""
    cmyk = as_cmyk(color)
    name = name_of(color)
    text = (f"{name} - C:{cmyk[0]:g}, M:{cmyk[1]:g}, "
            f"Y:{cmyk[2]:g}, K:{cmyk[3]:g}")
    if name == "Custom colour":
        ink, distance = nearest_ink(cmyk)
        if distance <= NEAREST_TOLERANCE:
            text += f" (close to {ink.name})"
    return text


def make_color(name: str) -> dict:
    """Build a project colour entry from a palette name."""
    ink = PALETTE_BY_NAME.get(name, PALETTE_BY_NAME["Black"])
    return {"name": ink.name, "cmyk": [ink.c, ink.m, ink.y, ink.k]}


def make_custom(c: float, m: float, y: float, k: float) -> dict:
    cmyk = [round(float(v), 1) for v in (c, m, y, k)]
    ink, distance = nearest_ink(cmyk)
    name = ink.name if distance <= 1.0 else "Custom colour"
    return {"name": name, "cmyk": cmyk}


def readability(color_a, color_b) -> dict:
    """Compare two ink mixes the way a reader would see them on paper."""
    cmyk_a, cmyk_b = as_cmyk(color_a), as_cmyk(color_b)
    ratio = calc.contrast_ratio(cmyk_a, cmyk_b)
    grade, advice = calc.readability_verdict(ratio)
    ink_a = calc.total_ink(cmyk_a)
    ink_b = calc.total_ink(cmyk_b)
    notes: list[str] = []
    if max(ink_a, ink_b) > 300:
        notes.append(
            f"Total ink {max(ink_a, ink_b):g}% is above the 300% that offset "
            "presses usually allow. The ink may not dry or may set off.")
    if abs(ink_a - ink_b) < 40 and ratio < 3.0:
        notes.append("Both colours carry a similar amount of ink, so they will "
                     "look almost the same on paper.")
    return {
        "ratio": ratio,
        "grade": grade,
        "advice": advice,
        "notes": notes,
        "ink_a": ink_a,
        "ink_b": ink_b,
        "description": (
            f"Contrast {ratio}:1, rated {grade}. {advice} "
            f"First colour: {describe(color_a)}. "
            f"Second colour: {describe(color_b)}."
            + (" " + " ".join(notes) if notes else "")),
    }
