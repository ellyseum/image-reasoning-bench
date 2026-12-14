"""Canvas geometry, box layouts and the base drawing every input starts from.

Canvas 1024 x 1024, white. Black divider rows 510..515. The scene occupies rows
0..505. Three boxes sit on baseline y 964, the first at x 101 with a 101 px gap
between boxes. A box rect is ``[x0, 964 - s, x0 + s, 964]`` inclusive, with a
14 px border in pure red, green or blue and a white interior.
"""

from __future__ import annotations

import os
from functools import cache
from pathlib import Path
from typing import TypedDict

import numpy as np
import numpy.typing as npt
from PIL import Image, ImageDraw, ImageFont

W = H = 1024
BASE_Y = 964
FIRST_X = 101
GAP = 101
BORDER = 14
DIV_Y0, DIV_Y1 = 510, 515
TOP_Y1 = 505
SIZES: dict[str, int] = {"small": 120, "medium": 200, "large": 300}
COLOURS: dict[str, tuple[int, int, int]] = {
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "blue": (0, 0, 255),
}
POSITIONS = ["left", "middle", "right"]

Rect = list[int]
Font = ImageFont.FreeTypeFont | ImageFont.ImageFont


class Box(TypedDict):
    position: str
    size: str
    colour: str
    rect: Rect


# Arial is the face the published inputs were drawn with. The remaining entries
# are fallbacks for machines without it; they change glyph pixels, not geometry.
_BOLD_CANDIDATES = [
    os.path.join(os.environ.get("WINDIR", "/nonexistent"), "Fonts", "arialbd.ttf"),
    "/usr/share/fonts/truetype/msttcorefonts/Arial_Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


@cache
def font_path() -> str | None:
    """Path of the bold face used for text, or None for Pillow's built-in font.

    ``IRBENCH_FONT`` overrides the search.
    """
    env = os.environ.get("IRBENCH_FONT")
    if env:
        return env
    for cand in _BOLD_CANDIDATES:
        if Path(cand).is_file():
            return cand
    return None


def font_is_reference() -> bool:
    """True when text is drawn with the face the published inputs used."""
    p = font_path()
    return p is not None and Path(p).name.lower().replace(" ", "_") in {"arialbd.ttf", "arial_bold.ttf"}


def font(size: int) -> Font:
    p = font_path()
    if p is None:
        return ImageFont.load_default(size)
    return ImageFont.truetype(p, size)


def make_layout(size_order: list[str], colour_order: list[str]) -> list[Box]:
    """Boxes left to right from three size names and three colour names."""
    boxes: list[Box] = []
    x = FIRST_X
    for i, (sz, col) in enumerate(zip(size_order, colour_order, strict=True)):
        s = SIZES[sz]
        boxes.append({"position": POSITIONS[i], "size": sz, "colour": col, "rect": [x, BASE_Y - s, x + s, BASE_Y]})
        x = x + s + GAP
    return boxes


def draw_base(boxes: list[Box]) -> Image.Image:
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle((0, DIV_Y0, W - 1, DIV_Y1), fill=(0, 0, 0))
    for b in boxes:
        x0, y0, x1, y1 = b["rect"]
        d.rectangle((x0, y0, x1, y1), fill=COLOURS[b["colour"]])
        d.rectangle((x0 + BORDER, y0 + BORDER, x1 - BORDER, y1 - BORDER), fill=(255, 255, 255))
    return img


def interior(rect: Rect, margin: int = 0) -> Rect:
    """Inclusive interior rect inside the border, shrunk by ``margin``."""
    x0, y0, x1, y1 = rect
    return [x0 + BORDER + margin, y0 + BORDER + margin, x1 - BORDER - margin, y1 - BORDER - margin]


def border_mask(boxes: list[Box]) -> npt.NDArray[np.bool_]:
    """True on the divider and on every box border."""
    m = np.zeros((H, W), bool)
    m[DIV_Y0 : DIV_Y1 + 1, :] = True
    for b in boxes:
        x0, y0, x1, y1 = b["rect"]
        m[y0 : y1 + 1, x0 : x1 + 1] = True
        ix0, iy0, ix1, iy1 = interior(b["rect"])
        m[iy0 : iy1 + 1, ix0 : ix1 + 1] = False
    return m
