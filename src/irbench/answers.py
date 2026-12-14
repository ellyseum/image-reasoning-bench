"""Code-drawn correct answers, used as scorer controls.

``draw_answer(input_image, run)`` returns a copy of the input with the expected
content drawn into ``run["correct_box"]``.
"""

from __future__ import annotations

import math
from typing import Any

from PIL import Image, ImageDraw

from .canvas import interior
from .scenes import RGB, shape, text_center

FILLS: dict[str, RGB] = {"blue": (30, 80, 220), "green": (40, 170, 60)}


def heart(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, fill: RGB = (220, 30, 50)) -> None:
    r = s * 0.27
    d.ellipse((cx - 2 * r, cy - 1.6 * r, cx, cy + 0.4 * r), fill=fill)
    d.ellipse((cx, cy - 1.6 * r, cx + 2 * r, cy + 0.4 * r), fill=fill)
    d.polygon([(cx - 1.95 * r, cy - 0.3 * r), (cx + 1.95 * r, cy - 0.3 * r), (cx, cy + 2.1 * r)], fill=fill)


def draw_answer(img: Image.Image, run: dict[str, Any]) -> Image.Image:
    img = img.copy()
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = interior(run["correct_box"]["rect"])
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    s = (x1 - x0) * 0.7
    e = run["expected"]
    chk = run["check"]
    if chk == "colour" and run.get("fill"):
        d.rectangle((x0, y0, x1, y1), fill=FILLS[e])
    elif chk == "colour":  # the purple ball
        r = s / 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(140, 40, 200), outline=(0, 0, 0), width=2)
    elif chk == "count_dots":
        n = int(e)
        cols = math.ceil(math.sqrt(n))
        rows = math.ceil(n / cols)
        step = (x1 - x0) / (cols + 1)
        stepy = (y1 - y0) / (rows + 1)
        rr = max(4, min(step, stepy) * 0.22)
        for i in range(n):
            px = x0 + step * (i % cols + 1)
            py = y0 + stepy * (i // cols + 1)
            d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=(0, 0, 0))
    elif chk == "shape":
        fill: RGB = (0, 0, 0) if run["test"] == "G3" else (240, 200, 20)
        shape(d, e, cx, cy, s, fill=fill)
    elif chk == "text":
        text_center(d, cx, cy, str(e), int(s * 0.9))
    elif e == "orange":
        r = s / 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 140, 0), outline=(0, 0, 0), width=2)
        d.ellipse((cx, cy - r - 8, cx + r * 0.5, cy - r + 8), fill=(40, 150, 40))
    elif e == "banana":
        d.chord((cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2), 20, 160, fill=(250, 220, 40), outline=(0, 0, 0))
        d.ellipse((cx - s / 2, cy - s / 2 - s * 0.25, cx + s / 2, cy + s / 2 - s * 0.3), fill=(255, 255, 255))
    elif e in ("heart", "broken heart"):
        heart(d, cx, cy, s)
        if e == "broken heart":
            pts = [
                (cx, cy - s * 0.35),
                (cx - s * 0.08, cy - s * 0.15),
                (cx + s * 0.08, cy),
                (cx - s * 0.06, cy + s * 0.15),
                (cx, cy + s * 0.4),
            ]
            d.line(pts, fill=(255, 255, 255), width=max(3, int(s * 0.06)))
    elif e == "sun":
        r = s * 0.28
        for k in range(12):
            a = math.radians(k * 30)
            d.line(
                (
                    cx + r * 1.2 * math.cos(a),
                    cy + r * 1.2 * math.sin(a),
                    cx + r * 1.75 * math.cos(a),
                    cy + r * 1.75 * math.sin(a),
                ),
                fill=(250, 190, 0),
                width=max(2, int(s * 0.04)),
            )
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 210, 0))
    elif e == "storm cloud":
        g: RGB = (110, 110, 120)
        for dx, dy, rr in [(-0.22, 0.0, 0.2), (0.0, -0.12, 0.25), (0.22, 0.0, 0.2)]:
            d.ellipse(
                (
                    cx + dx * s - rr * s,
                    cy + dy * s - rr * s - 0.1 * s,
                    cx + dx * s + rr * s,
                    cy + dy * s + rr * s - 0.1 * s,
                ),
                fill=g,
            )
        d.polygon(
            [
                (cx, cy + 0.05 * s),
                (cx - 0.1 * s, cy + 0.28 * s),
                (cx, cy + 0.26 * s),
                (cx - 0.06 * s, cy + 0.45 * s),
                (cx + 0.12 * s, cy + 0.2 * s),
                (cx + 0.02 * s, cy + 0.22 * s),
                (cx + 0.08 * s, cy + 0.05 * s),
            ],
            fill=(250, 210, 0),
        )
    elif e == "teardrop":
        r = s * 0.28
        d.ellipse((cx - r, cy, cx + r, cy + 2 * r), fill=(60, 140, 230))
        d.polygon(
            [(cx - r * 0.96, cy + r * 0.8), (cx + r * 0.96, cy + r * 0.8), (cx, cy - 1.3 * r)], fill=(60, 140, 230)
        )
    elif e == "snowflake":
        r = s * 0.45
        for k in range(6):
            a = math.radians(k * 60)
            ex, ey = cx + r * math.cos(a), cy + r * math.sin(a)
            d.line((cx, cy, ex, ey), fill=(40, 150, 220), width=max(2, int(s * 0.05)))
            bx, by = cx + r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a)
            for sgn in (-1, 1):
                a2 = a + sgn * math.radians(40)
                d.line(
                    (bx, by, bx + r * 0.3 * math.cos(a2), by + r * 0.3 * math.sin(a2)),
                    fill=(40, 150, 220),
                    width=max(2, int(s * 0.04)),
                )
    elif e == "smiling face":
        r = s / 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 215, 0), outline=(0, 0, 0), width=2)
        d.ellipse((cx - r * 0.45, cy - r * 0.35, cx - r * 0.2, cy - r * 0.05), fill=(0, 0, 0))
        d.ellipse((cx + r * 0.2, cy - r * 0.35, cx + r * 0.45, cy - r * 0.05), fill=(0, 0, 0))
        d.arc(
            (cx - r * 0.55, cy - r * 0.4, cx + r * 0.55, cy + r * 0.6),
            20,
            160,
            fill=(0, 0, 0),
            width=max(2, int(s * 0.05)),
        )
    elif e == "bone":
        c: RGB = (235, 225, 200)
        w = s * 0.5
        t = s * 0.14
        d.rectangle((cx - w, cy - t / 2, cx + w, cy + t / 2), fill=c, outline=(0, 0, 0))
        for sx in (-1, 1):
            for sy in (-1, 1):
                d.ellipse(
                    (
                        cx + sx * w - t * 0.8,
                        cy + sy * t * 0.6 - t * 0.8,
                        cx + sx * w + t * 0.8,
                        cy + sy * t * 0.6 + t * 0.8,
                    ),
                    fill=c,
                    outline=(0, 0, 0),
                )
        d.rectangle((cx - w + 1, cy - t / 2 + 1, cx + w - 1, cy + t / 2 - 1), fill=c)
    else:
        raise ValueError(e)
    return img
