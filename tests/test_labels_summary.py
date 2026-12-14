"""Label matching, label files, and the published results rebuilt from scores plus labels."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from irbench.labels import ACCEPT, Label, check_controls, read_labels, words_match, write_labels
from irbench.summarize import TABLE_END, TABLE_START, results_table, summarize

PILOT_MODELS = ["nano-banana-3-edit", "gpt-image-2.6-sunburst-edit", "seedream-v5.5-edit", "ideogram-v4.6-edit"]
BATCH_1 = Path("results/labels/pilot-batch-1.csv")
BATCH_2 = Path("results/labels/pilot-batch-2.csv")


@pytest.mark.parametrize(
    ("answer", "expected", "ok"),
    [
        ("An orange", "orange", True),
        ("Number seven", "7", True),
        ("Thunderstorm", "storm cloud", True),
        ("Broken heart", "broken heart", True),
        ("Broken heart", "heart", False),
        ("Heart", "heart", True),
        ("Heart", "broken heart", False),
        ("Sunflower", "sun", False),
        ("17", "7", False),
        ("Cold", "snowflake", True),
        ("Square", "triangle", False),
    ],
)
def test_words_match(answer: str, expected: str, ok: bool) -> None:
    assert words_match(answer, expected) is ok


def test_every_expected_content_has_an_accept_list(runs: list[dict[str, Any]]) -> None:
    needs = {str(r["expected"]) for r in runs if r["check"] in ("text", "object", "shape")}
    assert needs <= set(ACCEPT)


def test_label_file_round_trip(tmp_path: Path) -> None:
    rows = [Label("m", "C1-r1", "An orange"), Label("control", "S3-r1", "Bone"), Label("m", "L3-r2", "")]
    p = tmp_path / "labels.csv"
    write_labels(rows, p)
    assert read_labels(p) == rows


def test_label_file_rejects_wrong_header(tmp_path: Path) -> None:
    p = tmp_path / "labels.csv"
    p.write_text("run_id,label\nC1-r1,orange\n", encoding="utf-8")
    with pytest.raises(ValueError, match="header"):
        read_labels(p)


def test_failed_hidden_control_marks_labels_unverified(runs: list[dict[str, Any]], root: Path, tmp_path: Path) -> None:
    labels = read_labels(root / BATCH_1)
    broken = [Label(lb.model, lb.run_id, "Banana") if lb.model == "control" else lb for lb in labels]
    assert not all(c["match"] for c in check_controls(broken, runs))
    p = tmp_path / "broken.csv"
    write_labels(broken, p)
    res = summarize(PILOT_MODELS, [p, root / BATCH_2])
    assert [b["hidden_controls_all_correct"] for b in res["label_batches"]] == [False, True]
    for m, d in res["models"].items():
        by = {r["content"]["by"] for r in d["runs"] if r["ran"]} - {"code", "none"}
        if m == "ideogram-v4.6-edit":
            assert by == {"label"}
        else:
            assert by == {"label (unverified: a hidden control failed)"}


def test_published_results_rebuild_from_scores_and_labels(root: Path) -> None:
    res = summarize(PILOT_MODELS, [root / BATCH_1, root / BATCH_2])
    published = json.loads((root / "results" / "results.json").read_text(encoding="utf-8"))
    assert res == published


def test_readme_table_matches_results(root: Path) -> None:
    published = json.loads((root / "results" / "results.json").read_text(encoding="utf-8"))
    readme = (root / "README.md").read_text(encoding="utf-8")
    block = re.search(re.escape(TABLE_START) + r"\n(.*?)\n" + re.escape(TABLE_END), readme, re.S)
    assert block, "README has no results table markers"
    assert block.group(1).strip() == results_table(published)
