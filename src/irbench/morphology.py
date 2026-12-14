"""Binary-mask operations: connected components, erosion, dilation, hole filling, hull area."""

from __future__ import annotations

import numpy as np
import numpy.typing as npt

Mask = npt.NDArray[np.bool_]
Labels = npt.NDArray[np.int32]


def label(mask: Mask) -> tuple[Labels, dict[int, int]]:
    """4-connected component labelling by row runs and union-find.

    Returns the label image (0 = background) and a dict of label to pixel count.
    """
    h, w = mask.shape
    parent = [0]

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    labels = np.zeros((h, w), np.int32)
    prev_runs: list[tuple[int, int, int]] = []
    nxt = 1
    for y in range(h):
        row = mask[y]
        if not row.any():
            prev_runs = []
            continue
        padded = np.concatenate([[False], row, [False]])
        dif = np.diff(padded.astype(np.int8))
        starts = np.where(dif == 1)[0]
        ends = np.where(dif == -1)[0]  # exclusive
        runs: list[tuple[int, int, int]] = []
        j = 0
        for s, e in zip(starts.tolist(), ends.tolist(), strict=True):
            lab = 0
            while j < len(prev_runs) and prev_runs[j][1] <= s:
                j += 1
            k = j
            while k < len(prev_runs) and prev_runs[k][0] < e:
                pl = find(prev_runs[k][2])
                if lab == 0:
                    lab = pl
                elif pl != lab:
                    parent[max(pl, lab)] = min(pl, lab)
                    lab = min(pl, lab)
                k += 1
            if lab == 0:
                parent.append(nxt)
                lab = nxt
                nxt += 1
            labels[y, s:e] = lab
            runs.append((s, e, lab))
        prev_runs = runs
    if nxt == 1:
        return labels, {}
    roots = np.array([find(i) for i in range(nxt)], np.int32)
    labels = roots[labels]
    ids, counts = np.unique(labels[labels > 0], return_counts=True)
    return labels, dict(zip(ids.tolist(), counts.tolist(), strict=True))


def erode(mask: Mask, r: int = 1) -> Mask:
    """Erosion by a 3 x 3 square, ``r`` times."""
    m = mask.copy()
    for _ in range(r):
        p = np.pad(m, 1, constant_values=False)
        m = (
            p[1:-1, 1:-1]
            & p[:-2, 1:-1]
            & p[2:, 1:-1]
            & p[1:-1, :-2]
            & p[1:-1, 2:]
            & p[:-2, :-2]
            & p[:-2, 2:]
            & p[2:, :-2]
            & p[2:, 2:]
        )
    return m


def dilate(mask: Mask, r: int = 1) -> Mask:
    """Dilation by a 3 x 3 square, ``r`` times."""
    m = mask.copy()
    for _ in range(r):
        p = np.pad(m, 1, constant_values=False)
        m = (
            p[1:-1, 1:-1]
            | p[:-2, 1:-1]
            | p[2:, 1:-1]
            | p[1:-1, :-2]
            | p[1:-1, 2:]
            | p[:-2, :-2]
            | p[:-2, 2:]
            | p[2:, :-2]
            | p[2:, 2:]
        )
    return m


def fill_holes(mask: Mask) -> Mask:
    """Fill background regions that do not touch the image edge."""
    labels, _ = label(~mask)
    edge = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]])).tolist())
    holes = (~mask) & ~np.isin(labels, list(edge))
    return mask | holes


def convex_hull_area(points: npt.NDArray[np.integer]) -> float:
    """Area of the convex hull of (x, y) points, by the monotone chain."""
    pts: list[tuple[int, int]] = sorted({(int(p[0]), int(p[1])) for p in points.tolist()})
    if len(pts) < 3:
        return 0.0

    def cross(o: tuple[int, int], a: tuple[int, int], b: tuple[int, int]) -> int:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[int, int]] = []
    upper: list[tuple[int, int]] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    a = 0.0
    for i in range(len(hull)):
        x1, y1 = hull[i]
        x2, y2 = hull[(i + 1) % len(hull)]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2.0
