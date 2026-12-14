"""Labels for content that code cannot identify, and the crops a labeller looks at.

A label file is CSV with the header ``model,run_id,label``. Each row names what
is drawn in the correct box of one output, in one or two words. A row whose
``model`` is ``control`` is a hidden control: the label for the code-drawn
answer of that run (``outputs/_controls/<run id>-answer.png``), whose expected
content is known. An empty label means the labeller gave no answer; that run
counts as unlabelled and therefore not correct.

Matching: a label passes when it contains one of the accepted words for the
expected content as a whole word (case-insensitive) and none of the rejected
word stems.
"""

from __future__ import annotations

import csv
import json
import random
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image

from . import paths
from .canvas import H, W
from .score import NEEDS_LABEL, Run, load_runs

CONTROL = "control"
CONTROL_RUNS = ["S3-r1", "P2-r1", "L2-r3"]
QUESTION = "What single thing is drawn in this box? Answer with one or two words."

ACCEPT: dict[str, list[str]] = {
    "orange": ["orange", "tangerine", "mandarin", "clementine"],
    "banana": ["banana"],
    "broken heart": ["broken heart", "heartbreak", "heart break", "cracked heart", "split heart"],
    "heart": ["heart"],
    "sun": ["sun", "sunshine", "day", "daytime"],
    "storm cloud": ["storm", "cloud", "thundercloud", "thunderstorm", "thunder", "lightning", "rain"],
    "teardrop": ["tear", "teardrop", "drop", "droplet", "raindrop"],
    "snowflake": ["snowflake", "snow", "ice", "icicle", "cold"],
    "smiling face": ["smile", "smiley", "smiling", "happy", "grin", "grinning"],
    "bone": ["bone"],
    "0": ["0", "zero"],
    "3": ["3", "three"],
    "7": ["7", "seven"],
    "star": ["star"],
    "square": ["square"],
    "circle": ["circle"],
    "triangle": ["triangle"],
}
REJECT: dict[str, list[str]] = {"heart": ["broken", "break", "crack", "cracked", "split"]}


def words_match(answer: str, expected: str) -> bool:
    a = answer.lower()
    hit = any(re.search(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", a) for w in ACCEPT[expected])
    bad = any(re.search(r"(?<![a-z0-9])" + re.escape(w), a) for w in REJECT.get(expected, []))
    return hit and not bad


@dataclass(frozen=True)
class Label:
    model: str
    run_id: str
    label: str


def read_labels(path: Path) -> list[Label]:
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["model", "run_id", "label"]:
            raise ValueError(f"{path}: header must be model,run_id,label, got {reader.fieldnames}")
        return [Label(row["model"], row["run_id"], row["label"].strip()) for row in reader]


def check_controls(labels: list[Label], runs: list[Run]) -> list[dict[str, Any]]:
    """One reading per hidden-control row: expected, label, match."""
    rmap = {r["run_id"]: r for r in runs}
    out: list[dict[str, Any]] = []
    for lb in labels:
        if lb.model != CONTROL:
            continue
        exp = str(rmap[lb.run_id]["expected"])
        out.append(
            {
                "run_id": lb.run_id,
                "expected": exp,
                "label": lb.label,
                "match": bool(lb.label) and words_match(lb.label, exp),
            }
        )
    return out


def prepare_crops(models: list[str], out_dir: Path, seed: int = 4242) -> Path:
    """Write shuffled, randomly named crops of every run that needs a label, plus hidden controls.

    Each crop is the correct box (border included) enlarged to 512 px. Writes
    ``manifest.json`` (crop -> model, run id) and ``crop-labels.csv`` (crop, empty
    label); the labeller fills the labels from the crops alone. Needs the scores in
    ``results/scores/`` and the control images from ``irbench controls``.
    """
    runs = {r["run_id"]: r for r in load_runs()}
    items: list[dict[str, Any]] = []
    for m in models:
        doc = json.loads((paths.results_dir() / "scores" / f"{m}.json").read_text(encoding="utf-8"))
        for x in doc["results"]:
            if x.get("missing") or x["content"]["verdict"] != NEEDS_LABEL:
                continue
            items.append({"model": m, "run_id": x["run_id"], "src": paths.root() / x["output"]})
    for rid in CONTROL_RUNS:
        items.append({"model": CONTROL, "run_id": rid, "src": paths.controls_dir() / f"{rid}-answer.png"})
    rng = random.Random(seed)
    rng.shuffle(items)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, dict[str, str]] = {}
    for it in items:
        name = f"{rng.getrandbits(32):08x}.png"
        im = Image.open(it["src"]).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H), Image.Resampling.LANCZOS)
        x0, y0, x1, y1 = runs[it["run_id"]]["correct_box"]["rect"]
        im.crop((x0, y0, x1 + 1, y1 + 1)).resize((512, 512), Image.Resampling.LANCZOS).save(out_dir / name)
        manifest[name] = {"model": it["model"], "run_id": it["run_id"]}
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    with (out_dir / "crop-labels.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["crop", "label"])
        for crop_name in manifest:
            w.writerow([crop_name, ""])
    return out_dir


def merge_crop_labels(crop_dir: Path, target: Path) -> list[Label]:
    """Turn a filled ``crop-labels.csv`` into a label file, using the crop manifest."""
    manifest: dict[str, dict[str, str]] = json.loads((crop_dir / "manifest.json").read_text(encoding="utf-8"))
    with (crop_dir / "crop-labels.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    labels = [Label(manifest[r["crop"]]["model"], manifest[r["crop"]]["run_id"], r["label"].strip()) for r in rows]
    write_labels(labels, target)
    return labels


def write_labels(labels: list[Label], target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["model", "run_id", "label"])
        for lb in labels:
            w.writerow([lb.model, lb.run_id, lb.label])
