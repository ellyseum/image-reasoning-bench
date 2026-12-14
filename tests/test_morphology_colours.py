from __future__ import annotations

import numpy as np

from irbench.colours import name_colours
from irbench.morphology import convex_hull_area, dilate, erode, fill_holes, label


def test_label_counts_four_connected_components() -> None:
    m = np.zeros((10, 10), bool)
    m[1:3, 1:3] = True  # 4 px
    m[5:8, 5:9] = True  # 12 px
    m[3, 3] = True  # touches the first only diagonally: separate
    labels, sizes = label(m)
    assert sorted(sizes.values()) == [1, 4, 12]
    assert labels[0, 0] == 0


def test_label_merges_u_shape() -> None:
    m = np.zeros((5, 5), bool)
    m[0:4, 0] = True
    m[0:4, 4] = True
    m[3, :] = True
    _, sizes = label(m)
    assert list(sizes.values()) == [11]


def test_erode_dilate_and_fill() -> None:
    m = np.zeros((9, 9), bool)
    m[2:7, 2:7] = True
    assert erode(m, 1).sum() == 9
    assert dilate(m, 1).sum() == 49
    ring = m.copy()
    ring[4, 4] = False
    assert fill_holes(ring).sum() == 25


def test_convex_hull_area_of_square() -> None:
    pts = np.array([[0, 0], [10, 0], [10, 10], [0, 10], [5, 5]])
    assert convex_hull_area(pts) == 100.0


def test_name_colours() -> None:
    px = np.array(
        [[255, 0, 0], [0, 255, 0], [0, 0, 255], [140, 40, 200], [255, 255, 255], [0, 0, 0], [128, 128, 128]],
        np.uint8,
    )
    assert name_colours(px).tolist() == ["red", "green", "blue", "purple", "white", "black", "grey"]
