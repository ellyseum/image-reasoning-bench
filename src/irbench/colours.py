"""Name the colour of each pixel from its hue, saturation and value."""

from __future__ import annotations

import numpy as np
import numpy.typing as npt

ACHROMATIC = ("white", "black", "grey")


def name_colours(rgb: npt.NDArray[np.uint8]) -> npt.NDArray[np.object_]:
    """Colour name per pixel for an (N, 3) RGB array.

    Names: black (value < 0.25), white (value >= 0.85, saturation < 0.15), grey
    (everything not chromatic), and for value >= 0.25 with saturation >= 0.30 a hue
    band: red 345..15, orange 15..45 (brown when value < 0.6), yellow 45..70,
    green 70..170, cyan 170..200, blue 200..255, purple 255..300, pink 300..345.
    """
    f = rgb.astype(np.float32) / 255.0
    mx = f.max(1)
    mn = f.min(1)
    c = mx - mn
    r, g, b = f[:, 0], f[:, 1], f[:, 2]
    hue = np.zeros(len(f), np.float32)
    nz = c > 1e-6
    rm = nz & (mx == r)
    gm = nz & (mx == g) & ~rm
    bm = nz & ~rm & ~gm
    hue[rm] = (60 * ((g[rm] - b[rm]) / c[rm])) % 360
    hue[gm] = 60 * ((b[gm] - r[gm]) / c[gm]) + 120
    hue[bm] = 60 * ((r[bm] - g[bm]) / c[bm]) + 240
    sat = np.where(mx > 0, c / np.maximum(mx, 1e-6), 0)
    out = np.empty(len(f), dtype=object)
    out[:] = "grey"
    out[mx < 0.25] = "black"
    out[(mx >= 0.85) & (sat < 0.15)] = "white"
    chrom = (mx >= 0.25) & (sat >= 0.30)

    def band(lo: float, hi: float, name: str) -> None:
        out[chrom & (hue >= lo) & (hue < hi)] = name

    band(0, 15, "red")
    band(345, 360.1, "red")
    band(15, 45, "orange")
    band(45, 70, "yellow")
    band(70, 170, "green")
    band(170, 200, "cyan")
    band(200, 255, "blue")
    band(255, 300, "purple")
    band(300, 345, "pink")
    out[chrom & (hue >= 15) & (hue < 45) & (mx < 0.6)] = "brown"
    return out
