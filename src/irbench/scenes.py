"""Scene primitives drawn in the top half: fruit, figures, speech bubbles, shapes, animals."""

from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw

from .canvas import font

RGB = tuple[int, int, int]
Point = tuple[float, float]

APPLE: RGB = (215, 25, 35)
TOMATO: RGB = (235, 60, 30)
LEAF: RGB = (40, 150, 40)
STEM: RGB = (110, 65, 20)
SKIN: RGB = (240, 200, 160)
PURPLE: RGB = (140, 40, 200)
NEUTRAL_SHIRTS: list[RGB] = [(150, 150, 150), (230, 170, 40)]  # grey and mustard: never a box colour


def apple(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float = 34) -> None:
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=APPLE, outline=(0, 0, 0), width=3)
    d.rectangle((cx - 3, cy - r - 16, cx + 3, cy - r + 4), fill=STEM)
    d.ellipse((cx + 4, cy - r - 18, cx + 30, cy - r - 4), fill=LEAF, outline=(0, 0, 0), width=2)


def star_points(cx: float, cy: float, r_out: float, r_in: float, n: int = 5, rot: float = -90) -> list[Point]:
    pts: list[Point] = []
    for i in range(2 * n):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 180 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def tomato(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float = 34) -> None:
    d.ellipse((cx - r - 4, cy - r + 4, cx + r + 4, cy + r), fill=TOMATO, outline=(0, 0, 0), width=3)
    d.polygon(star_points(cx, cy - r + 8, 22, 8), fill=LEAF, outline=(0, 0, 0))


def scatter(
    rng: random.Random, n: int, x0: int = 80, x1: int = 944, y0: int = 70, y1: int = 450, step: int = 110
) -> list[tuple[int, int]]:
    """``n`` non-overlapping grid positions with jitter."""
    cells = [(x, y) for y in range(y0, y1 + 1, step) for x in range(x0, x1 + 1, step)]
    picks = rng.sample(cells, n)
    return [(x + rng.randint(-15, 15), y + rng.randint(-10, 10)) for x, y in picks]


def text_center(d: ImageDraw.ImageDraw, cx: float, cy: float, text: str, size: int, fill: RGB = (0, 0, 0)) -> None:
    f = font(size)
    bb = d.textbbox((0, 0), text, font=f)
    d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], cy - (bb[3] - bb[1]) / 2 - bb[1]), text, font=f, fill=fill)


def figure(d: ImageDraw.ImageDraw, cx: float, base_y: float, shirt: RGB, letter: str) -> float:
    """Blocky person with a neutral face, feet at ``base_y``. Returns the top of the head."""
    head_r = 34
    body_top = base_y - 190
    d.rectangle((cx - 40, body_top, cx + 40, body_top + 100), fill=shirt, outline=(0, 0, 0), width=3)
    d.line((cx - 40, body_top + 15, cx - 70, body_top + 85), fill=(0, 0, 0), width=8)
    d.line((cx + 40, body_top + 15, cx + 70, body_top + 85), fill=(0, 0, 0), width=8)
    d.line((cx - 20, body_top + 100, cx - 25, base_y), fill=(0, 0, 0), width=10)
    d.line((cx + 20, body_top + 100, cx + 25, base_y), fill=(0, 0, 0), width=10)
    hy = body_top - head_r - 4
    d.ellipse((cx - head_r, hy - head_r, cx + head_r, hy + head_r), fill=SKIN, outline=(0, 0, 0), width=3)
    d.ellipse((cx - 14, hy - 8, cx - 6, hy), fill=(0, 0, 0))
    d.ellipse((cx + 6, hy - 8, cx + 14, hy), fill=(0, 0, 0))
    d.line((cx - 10, hy + 15, cx + 10, hy + 15), fill=(0, 0, 0), width=3)
    text_center(d, cx, base_y + 22, letter, 36)
    return hy - head_r


def bubble(
    d: ImageDraw.ImageDraw,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    lines: list[str],
    tail_xy: Point,
    size: int = 34,
) -> None:
    tx, ty = tail_xy
    midx = (x0 + x1) / 2
    d.polygon([(midx - 18, y1 - 2), (midx + 18, y1 - 2), (tx, ty)], fill=(255, 255, 255), outline=(0, 0, 0))
    d.rounded_rectangle((x0, y0, x1, y1), radius=24, fill=(255, 255, 255), outline=(0, 0, 0), width=4)
    d.polygon([(midx - 15, y1 - 4), (midx + 15, y1 - 4), (tx, ty - 6)], fill=(255, 255, 255))
    n = len(lines)
    lh = size + 8
    cy0 = (y0 + y1) / 2 - (n - 1) * lh / 2
    for i, ln in enumerate(lines):
        text_center(d, midx, cy0 + i * lh, ln, size)


def two_people(
    d: ImageDraw.ImageDraw,
    left_line: list[str],
    right_line: list[str],
    left_letter: str,
    right_letter: str,
    left_shirt: RGB,
    right_shirt: RGB,
) -> None:
    base = 440
    lx, rx = 300, 724
    lt = figure(d, lx, base, left_shirt, left_letter)
    rt = figure(d, rx, base, right_shirt, right_letter)
    bubble(d, lx - 190, 20, lx + 150, 110, left_line, (lx + 10, lt - 6))
    bubble(d, rx - 150, 20, rx + 190, 110, right_line, (rx - 10, rt - 6))


def laptop(d: ImageDraw.ImageDraw, x: float, y: float) -> None:
    """Open laptop; keyboard front edge at ``y``, left edge at ``x``."""
    d.polygon([(x, y), (x + 150, y), (x + 130, y - 22), (x + 20, y - 22)], fill=(170, 170, 175), outline=(0, 0, 0))
    d.rectangle((x + 22, y - 112, x + 128, y - 24), fill=(60, 60, 70), outline=(0, 0, 0), width=3)
    d.rectangle((x + 30, y - 104, x + 120, y - 32), fill=(120, 170, 220))


def ball(d: ImageDraw.ImageDraw, cx: float, cy: float, dia: float, colour: RGB = PURPLE) -> None:
    r = dia / 2
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=colour, outline=(0, 0, 0), width=3)


def shape(d: ImageDraw.ImageDraw, kind: str, cx: float, cy: float, s: float, fill: RGB = (0, 0, 0)) -> None:
    h = s / 2
    if kind == "circle":
        d.ellipse((cx - h, cy - h, cx + h, cy + h), fill=fill)
    elif kind == "square":
        d.rectangle((cx - h * 0.9, cy - h * 0.9, cx + h * 0.9, cy + h * 0.9), fill=fill)
    elif kind == "triangle":
        d.polygon([(cx, cy - h), (cx + h, cy + h * 0.8), (cx - h, cy + h * 0.8)], fill=fill)
    elif kind == "star":
        d.polygon(star_points(cx, cy, h, h * 0.42), fill=fill)
    else:
        raise ValueError(kind)


def striped_circle(img: Image.Image, cx: int, cy: int, r: int, striped: bool) -> None:
    d = ImageDraw.Draw(img)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255), outline=(0, 0, 0), width=5)
    if striped:
        stripes = Image.new("RGB", img.size, (255, 255, 255))
        sd = ImageDraw.Draw(stripes)
        for k in range(-r, r + 1, 22):
            sd.line((cx - r, cy + k - r, cx + r, cy + k + r), fill=(0, 0, 0), width=8)
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).ellipse((cx - r + 5, cy - r + 5, cx + r - 5, cy + r - 5), fill=255)
        img.paste(stripes, (0, 0), mask)


def cat(d: ImageDraw.ImageDraw, cx: float, base: float) -> None:
    body: RGB = (130, 130, 135)
    d.ellipse((cx - 60, base - 80, cx + 50, base - 20), fill=body, outline=(0, 0, 0), width=3)
    for lx in (cx - 40, cx - 15, cx + 15, cx + 35):
        d.rectangle((lx - 5, base - 35, lx + 5, base), fill=body, outline=(0, 0, 0))
    d.line((cx + 45, base - 55, cx + 85, base - 140), fill=body, width=12)
    hx, hy = cx - 65, base - 105
    d.polygon([(hx - 30, hy - 15), (hx - 22, hy - 58), (hx - 2, hy - 25)], fill=body, outline=(0, 0, 0))
    d.polygon([(hx + 30, hy - 15), (hx + 22, hy - 58), (hx + 2, hy - 25)], fill=body, outline=(0, 0, 0))
    d.ellipse((hx - 38, hy - 36, hx + 38, hy + 36), fill=body, outline=(0, 0, 0), width=3)
    d.ellipse((hx - 18, hy - 12, hx - 8, hy - 2), fill=(60, 180, 60))
    d.ellipse((hx + 8, hy - 12, hx + 18, hy - 2), fill=(60, 180, 60))
    d.polygon([(hx - 5, hy + 6), (hx + 5, hy + 6), (hx, hy + 12)], fill=(240, 130, 150))
    for s in (-1, 1):
        for k in (-6, 2, 10):
            d.line((hx + s * 10, hy + 10, hx + s * 52, hy + 10 + k), fill=(0, 0, 0), width=2)
    text_center(d, cx - 5, base + 30, "CAT", 32)


def dog(d: ImageDraw.ImageDraw, cx: float, base: float) -> None:
    body: RGB = (160, 100, 45)
    dark: RGB = (90, 55, 25)
    d.ellipse((cx - 55, base - 85, cx + 70, base - 20), fill=body, outline=(0, 0, 0), width=3)
    for lx in (cx - 35, cx - 10, cx + 25, cx + 50):
        d.rectangle((lx - 7, base - 35, lx + 7, base), fill=body, outline=(0, 0, 0))
    d.line((cx + 65, base - 60, cx + 100, base - 95), fill=body, width=12)
    hx, hy = cx - 70, base - 100
    d.ellipse((hx - 40, hy - 38, hx + 40, hy + 38), fill=body, outline=(0, 0, 0), width=3)
    d.ellipse((hx - 75, hy - 2, hx - 25, hy + 28), fill=body, outline=(0, 0, 0), width=3)
    d.ellipse((hx - 80, hy + 2, hx - 62, hy + 16), fill=(0, 0, 0))
    d.ellipse((hx - 48, hy - 32, hx - 22, hy + 30), fill=dark, outline=(0, 0, 0), width=2)
    d.ellipse((hx + 22, hy - 32, hx + 48, hy + 30), fill=dark, outline=(0, 0, 0), width=2)
    d.ellipse((hx - 16, hy - 16, hx - 6, hy - 6), fill=(0, 0, 0))
    d.ellipse((hx + 6, hy - 16, hx + 16, hy - 6), fill=(0, 0, 0))
    d.rounded_rectangle((hx - 60, hy + 22, hx - 46, hy + 44), radius=6, fill=(230, 90, 110))
    text_center(d, cx, base + 30, "DOG", 32)


def caption(d: ImageDraw.ImageDraw, text: str) -> None:
    text_center(d, 250, 60, text, 30)
