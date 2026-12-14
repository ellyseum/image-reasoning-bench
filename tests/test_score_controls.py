"""The scorer's controls: each guard must pass a correct answer and fail the matching wrong one."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from PIL import Image, ImageDraw

from irbench import paths
from irbench.answers import draw_answer
from irbench.score import NEEDS_LABEL, WRONG_ALT, Tolerance, all_checks_pass, controls, load_runs, score_run

RUN_IDS = [r["run_id"] for r in load_runs()]


def _run(runs: list[dict[str, Any]], run_id: str) -> dict[str, Any]:
    return next(r for r in runs if r["run_id"] == run_id)


def _input(run: dict[str, Any]) -> Image.Image:
    return Image.open(paths.root() / run["input"]).convert("RGB")


@pytest.mark.parametrize("run_id", RUN_IDS)
def test_untouched_input_fails_right_box(runs: list[dict[str, Any]], tolerance: Tolerance, run_id: str) -> None:
    run = _run(runs, run_id)
    res = score_run(run, paths.root() / run["input"], tolerance)
    assert res["right_box"] is False
    assert res["changed_boxes"] == []


@pytest.mark.parametrize("run_id", RUN_IDS)
def test_code_drawn_answer_passes_every_check(
    runs: list[dict[str, Any]], tolerance: Tolerance, tmp_path: Path, run_id: str
) -> None:
    run = _run(runs, run_id)
    p = tmp_path / "answer.png"
    draw_answer(_input(run), run).save(p)
    res = score_run(run, p, tolerance)
    assert all_checks_pass(res), res
    if run["check"] in ("colour", "count_dots"):
        assert res["content"]["verdict"] == "pass"
    if run["check"] in ("text", "object"):
        assert res["content"]["verdict"] == NEEDS_LABEL


@pytest.mark.parametrize("run_id", RUN_IDS)
def test_right_content_in_wrong_box_fails(
    runs: list[dict[str, Any]], tolerance: Tolerance, tmp_path: Path, run_id: str
) -> None:
    run = _run(runs, run_id)
    for other in (b for b in run["layout"] if b["rect"] != run["correct_box"]["rect"]):
        p = tmp_path / f"wrong-{other['position']}.png"
        draw_answer(_input(run), dict(run, correct_box=other)).save(p)
        res = score_run(run, p, tolerance)
        assert res["right_box"] is False, other["position"]
        assert res["content"]["verdict"] == "fail"


CODE_CHECKED = [
    r["run_id"]
    for r in load_runs()
    if r["check"] in ("shape", "count_dots") or (r["check"] == "colour" and r.get("fill"))
]


@pytest.mark.parametrize("run_id", CODE_CHECKED)
def test_wrong_content_in_right_box_fails(
    runs: list[dict[str, Any]], tolerance: Tolerance, tmp_path: Path, run_id: str
) -> None:
    run = _run(runs, run_id)
    alt = int(run["expected"]) + 1 if run["check"] == "count_dots" else WRONG_ALT[run["expected"]]
    p = tmp_path / "wrong-content.png"
    draw_answer(_input(run), dict(run, expected=alt)).save(p)
    res = score_run(run, p, tolerance)
    assert res["right_box"] is True
    assert res["content"]["verdict"] == "fail"


def test_stray_mark_in_scene_fails_nothing_extra(
    runs: list[dict[str, Any]], tolerance: Tolerance, tmp_path: Path
) -> None:
    run = _run(runs, "C1-r1")
    im = draw_answer(_input(run), run)
    ImageDraw.Draw(im).ellipse((600, 380, 630, 410), fill=(0, 160, 0))
    p = tmp_path / "stray.png"
    im.save(p)
    res = score_run(run, p, tolerance)
    assert res["right_box"] is True
    assert res["nothing_extra"] is False


def test_full_control_run_reports_every_guard(tmp_path: Path) -> None:
    out = controls(cdir=tmp_path)
    assert out["untouched_input"]["verdict"] == "PASS (all fail right_box)"
    assert out["drawn_answer"]["verdict"] == "PASS"
    neg = out["negative_controls"]
    assert neg["not_failed"] == []
    assert neg["wrong_box_failed"] == neg["wrong_box_of"] == len(RUN_IDS)
    assert neg["stray_mark_failed"] == neg["stray_mark_of"] == len(RUN_IDS)
    assert neg["wrong_content_failed"] == neg["wrong_content_of"] == len(CODE_CHECKED)
