"""The generator reproduces the published run list, inputs and reference layouts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from PIL import Image

from irbench.canvas import BORDER, draw_base, font_is_reference, interior, make_layout
from irbench.generate import TAIL, write


@pytest.fixture(scope="module")
def generated(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("gen")
    write(out)
    return out


def test_run_list_matches_published(generated: Path, root: Path) -> None:
    new = json.loads((generated / "data" / "runs.json").read_text(encoding="utf-8"))
    old = json.loads((root / "data" / "runs.json").read_text(encoding="utf-8"))
    assert new == old


@pytest.mark.skipif(not font_is_reference(), reason="the published inputs were drawn with Arial Bold")
def test_inputs_match_published_pixels(generated: Path, root: Path, runs: list[dict[str, Any]]) -> None:
    for r in runs:
        a = np.asarray(Image.open(generated / r["input"]).convert("RGB"))
        b = np.asarray(Image.open(root / r["input"]).convert("RGB"))
        assert np.array_equal(a, b), r["run_id"]


def test_inputs_match_published_outside_text(generated: Path, root: Path, runs: list[dict[str, Any]]) -> None:
    """Box layout and borders are font-independent and must match on any machine."""
    for r in runs:
        a = np.asarray(Image.open(generated / r["input"]).convert("RGB"))
        b = np.asarray(Image.open(root / r["input"]).convert("RGB"))
        assert np.array_equal(a[506:], b[506:]), r["run_id"]


def test_reference_layouts_redraw_identically(root: Path) -> None:
    layouts = json.loads((root / "data" / "layouts.json").read_text(encoding="utf-8"))
    for lay in layouts:
        a = np.asarray(draw_base(lay["boxes"]))
        b = np.asarray(Image.open(root / lay["file"]).convert("RGB"))
        assert np.array_equal(a, b), lay["file"]


def test_layout_geometry() -> None:
    boxes = make_layout(["small", "large", "medium"], ["red", "green", "blue"])
    assert [b["rect"] for b in boxes] == [[101, 844, 221, 964], [322, 664, 622, 964], [723, 764, 923, 964]]
    assert interior(boxes[0]["rect"]) == [101 + BORDER, 844 + BORDER, 221 - BORDER, 964 - BORDER]


def test_every_run_is_well_formed(runs: list[dict[str, Any]]) -> None:
    assert len(runs) == 45
    assert len({r["run_id"] for r in runs}) == 45
    for r in runs:
        assert r["prompt"].endswith(TAIL)
        assert r["correct_box"]["rect"] in [b["rect"] for b in r["layout"]]
        assert sorted(b["size"] for b in r["layout"]) == ["large", "medium", "small"]
        assert sorted(b["colour"] for b in r["layout"]) == ["blue", "green", "red"]
