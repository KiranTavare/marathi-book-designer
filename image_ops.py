"""image_ops.py -- the picture on the cover, adjusted and made print ready.

Every placed picture goes through here before it reaches the PDF:

1. the crop is taken, as a percentage box of the original picture;
2. brightness, contrast, saturation, greyscale and blur are applied;
3. a background colour can be knocked out, with a tolerance;
4. a colour overlay can be laid over what is left;
5. the result is converted to CMYK and written as a JPEG.

Step 5 is the one that matters for print: WeasyPrint passes a CMYK JPEG straight
into the PDF with no RGB anywhere, so a photograph does not quietly break the
"all CMYK" promise the rest of the program keeps.

Results are cached by a fingerprint of the file and the settings, so redrawing
the cover does not re-do the work, and changing one number only redoes that
picture once.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path
from typing import Optional

from PIL import Image, ImageChops, ImageEnhance, ImageFilter

import colors as col

# A picture printed on the cover is prepared at this resolution. 300 dpi is what
# a press expects for photographs, and the adjustment maths (blur in particular)
# is done in those pixels.
DPI = 300


def _cache_folder() -> Path:
    folder = Path(tempfile.gettempdir()) / "naynit-picture-cache"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _backdrop_cmyk(backdrop) -> tuple[int, int, int, int]:
    """The cover's own colour, as CMYK, for a picture to melt into."""
    if not backdrop:
        return (0, 0, 0, 0)
    cyan, magenta, yellow, black = col.as_cmyk(backdrop)
    return tuple(int(round(max(0.0, min(100.0, value)) * 2.55))
                 for value in (cyan, magenta, yellow, black))


def _edge_fade_mask(size: tuple[int, int], percent: float):
    """A mask that is solid in the middle and clear at every edge.

    The percentage is how far the fade reaches in from each side, measured
    against that side's own length, so a tall picture fades the same distance
    all the way round instead of in a lopsided way.
    """
    width, height = size
    amount = max(0.0, min(50.0, float(percent))) / 100.0
    if amount <= 0:
        return None

    def ramp(length: int, reach: int) -> list[int]:
        values = [255] * length
        for index in range(min(reach, length // 2)):
            step = (index + 0.5) / reach
            level = int(round(255 * (step * step * (3 - 2 * step))))
            values[index] = level
            values[length - 1 - index] = level
        return values

    across = Image.new("L", (width, 1))
    across.putdata(ramp(width, max(1, int(round(width * amount)))))
    down = Image.new("L", (1, height))
    down.putdata(ramp(height, max(1, int(round(height * amount)))))
    return ImageChops.multiply(across.resize((width, height)),
                               down.resize((width, height)))


def _fingerprint(element, backdrop=None) -> str:
    try:
        stat = os.stat(element.image_path)
        stamp = f"{stat.st_mtime_ns}:{stat.st_size}"
    except OSError:
        stamp = "missing"
    bits = [
        element.image_path, stamp,
        f"{element.crop_left_pct:g}", f"{element.crop_top_pct:g}",
        f"{element.crop_w_pct:g}", f"{element.crop_h_pct:g}",
        f"{element.brightness:g}", f"{element.contrast:g}",
        f"{element.saturation:g}", str(bool(element.greyscale)),
        f"{element.blur_mm:g}",
        str(element.overlay_color), f"{element.overlay_pct:g}",
        str(element.bg_color), f"{element.bg_tolerance:g}",
        f"{getattr(element, 'edge_fade_pct', 0):g}",
        ",".join(str(part) for part in _backdrop_cmyk(backdrop)),
    ]
    return hashlib.sha1("|".join(bits).encode("utf-8")).hexdigest()[:16]


def _crop_box(element, width: int, height: int) -> tuple[int, int, int, int]:
    left = max(0.0, min(99.0, float(element.crop_left_pct)))
    top = max(0.0, min(99.0, float(element.crop_top_pct)))
    box_w = max(1.0, min(100.0 - left, float(element.crop_w_pct)))
    box_h = max(1.0, min(100.0 - top, float(element.crop_h_pct)))
    x0 = int(round(width * left / 100.0))
    y0 = int(round(height * top / 100.0))
    x1 = int(round(width * (left + box_w) / 100.0))
    y1 = int(round(height * (top + box_h) / 100.0))
    x1 = max(x0 + 1, min(width, x1))
    y1 = max(y0 + 1, min(height, y1))
    return x0, y0, x1, y1


def _remove_background(image: Image.Image, colour: dict, tolerance: float) -> Image.Image:
    """Make one colour transparent, within a tolerance, from the edges inwards.

    This is the old, predictable tool: the colour you name is knocked out where
    it touches the edge of the picture, and everything connected to it follows.
    It does not trace hair or separate a person from a busy street.
    """
    if not colour or tolerance <= 0:
        return image
    from PIL import ImageDraw  # local: only needed here

    red, green, blue = [int(round(value * 255)) for value in col.as_rgb(colour)]
    limit = int(round(max(1.0, min(100.0, tolerance)) * 2.55))

    rgb = image.convert("RGB")
    width, height = rgb.size
    mask = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(mask)
    pixels = rgb.load()
    # Flood from the four edges: anything connected to the border and within the
    # tolerance of the chosen colour becomes part of the background.
    from collections import deque

    queue = deque()
    seen = bytearray(width * height)
    for x in range(width):
        queue.append((x, 0))
        queue.append((x, height - 1))
    for y in range(height):
        queue.append((0, y))
        queue.append((width - 1, y))
    while queue:
        x, y = queue.popleft()
        if x < 0 or y < 0 or x >= width or y >= height:
            continue
        index = y * width + x
        if seen[index]:
            continue
        seen[index] = 1
        r, g, b = pixels[x, y][:3]
        if (abs(r - red) + abs(g - green) + abs(b - blue)) > limit:
            continue
        draw.point((x, y), 255)
        queue.append((x + 1, y))
        queue.append((x - 1, y))
        queue.append((x, y + 1))
        queue.append((x, y - 1))

    out = image.convert("RGBA")
    out.putalpha(Image.composite(Image.new("L", (width, height), 0),
                                 out.getchannel("A"), mask))
    return out


def _apply_overlay(image: Image.Image, colour: dict, percent: float) -> Image.Image:
    if not colour or percent <= 0:
        return image
    amount = max(0.0, min(100.0, float(percent))) / 100.0
    red, green, blue = [int(round(value * 255)) for value in col.as_rgb(colour)]
    tint = Image.new("RGBA", image.size, (red, green, blue, 255))
    base = image.convert("RGBA")
    # A tint laid over the picture: the named colour at the chosen strength.
    return Image.blend(base, tint, amount)


def processed_path(element, backdrop=None) -> Optional[Path]:
    """The print-ready CMYK JPEG for this picture, or None if there is none.

    ``backdrop`` is the cover's background colour. A picture whose edges are
    faded, or whose background has been knocked out, is laid onto that colour
    rather than onto white, so it becomes part of the page.
    """
    if not element.image_path:
        return None
    source = Path(element.image_path)
    if not source.exists():
        return None
    target = _cache_folder() / f"{_fingerprint(element, backdrop)}.jpg"
    if target.exists():
        return target

    with Image.open(source) as opened:
        image = opened.convert("RGB")
        box = _crop_box(element, image.width, image.height)
        image = image.crop(box)

        if element.brightness:
            image = ImageEnhance.Brightness(image).enhance(
                1.0 + float(element.brightness) / 100.0)
        if element.contrast:
            image = ImageEnhance.Contrast(image).enhance(
                1.0 + float(element.contrast) / 100.0)
        if element.saturation:
            image = ImageEnhance.Color(image).enhance(
                1.0 + float(element.saturation) / 100.0)
        if element.greyscale:
            image = image.convert("L").convert("RGB")
        if element.blur_mm > 0:
            # Millimetres, so the softness looks the same on a small cover and a
            # large one rather than depending on the file's pixel size.
            radius = max(0.1, float(element.blur_mm) / 25.4 * DPI / 6.0)
            image = image.filter(ImageFilter.GaussianBlur(radius))

        if element.bg_color and element.bg_tolerance > 0:
            image = _remove_background(image, element.bg_color,
                                       element.bg_tolerance)
        if element.overlay_color and element.overlay_pct > 0:
            image = _apply_overlay(image, element.overlay_color,
                                   element.overlay_pct)

        if image.mode == "RGBA":
            # Transparent areas become the page colour when one is known, and
            # paper white when it is not, so nothing goes black on the way
            # into CMYK.
            alpha = image.getchannel("A")
            image = image.convert("RGB").convert("CMYK")
            page = Image.new("CMYK", image.size, _backdrop_cmyk(backdrop))
            image = Image.composite(image, page, alpha)
        else:
            image = image.convert("CMYK")

        fade = getattr(element, "edge_fade_pct", 0)
        if fade and fade > 0:
            mask = _edge_fade_mask(image.size, fade)
            if mask is not None:
                page = Image.new("CMYK", image.size, _backdrop_cmyk(backdrop))
                image = Image.composite(image, page, mask)

        # Bigger than any cover needs, but kept sane: a 300 dpi full wrap at the
        # largest trim is about 3800 pixels across.
        longest = max(image.size)
        if longest > 6000:
            scale = 6000 / longest
            image = image.resize((max(1, int(image.width * scale)),
                                  max(1, int(image.height * scale))),
                                 Image.LANCZOS)

        image.save(target, "JPEG", quality=92, dpi=(DPI, DPI))
    return target


def describe(element) -> str:
    """What has been done to this picture, in words a person can hear."""
    if not element.image_path:
        return "No picture chosen for this element yet."
    name = Path(element.image_path).name
    bits = [f"Picture {name}"]
    if (element.crop_left_pct or element.crop_top_pct
            or element.crop_w_pct < 100 or element.crop_h_pct < 100):
        bits.append(
            f"cropped from {element.crop_left_pct:g} per cent from the left and "
            f"{element.crop_top_pct:g} per cent from the top, keeping "
            f"{element.crop_w_pct:g} per cent of the width and "
            f"{element.crop_h_pct:g} per cent of the height")
    else:
        bits.append("not cropped")
    for label, value in (("brightness", element.brightness),
                         ("contrast", element.contrast),
                         ("saturation", element.saturation)):
        if value:
            direction = "more" if value > 0 else "less"
            bits.append(f"{abs(value):g} per cent {direction} {label}")
    if element.greyscale:
        bits.append("greyscale")
    if element.blur_mm:
        bits.append(f"blurred by {element.blur_mm:g} millimetres")
    if element.bg_color and element.bg_tolerance:
        bits.append("background colour removed, "
                    f"{col.name_of(element.bg_color)}, "
                    f"tolerance {element.bg_tolerance:g}")
    if element.overlay_color and element.overlay_pct:
        bits.append(f"{element.overlay_pct:g} per cent "
                    f"{col.name_of(element.overlay_color)} laid over it")
    fade = getattr(element, "edge_fade_pct", 0)
    if fade:
        bits.append(f"edges faded into the background by {fade:g} per cent")
    bits.append(f"placed {element.w_mm:g} by {element.h_mm:g} millimetres")
    return ", ".join(bits) + "."
