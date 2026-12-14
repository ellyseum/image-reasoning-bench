"""Combine code scores and labels into per-run results, per-model summaries and the README table."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from . import paths
from .labels import CONTROL, check_controls, read_labels, words_match
from .score import BOX_SHARE, NEEDS_LABEL, load_runs

CATEGORIES = ["counting", "people", "language", "space", "logic"]
TESTS = ["C1", "C2", "C3", "P1", "P2", "P3", "L1", "L2", "L3", "S1", "S2", "S3", "G1", "G2", "G3"]
TABLE_START = "<!-- results-table:start -->"
TABLE_END = "<!-- results-table:end -->"


def load_models() -> dict[str, dict[str, str]]:
    models: dict[str, dict[str, str]] = json.loads((paths.results_dir() / "models.json").read_text(encoding="utf-8"))
    return models


def summarize(models: list[str], label_files: list[Path]) -> dict[str, Any]:
    """Per-run rows and per-model summaries.

    Each label file is one labelling batch with its own hidden controls. A
    model's labels are verified when every hidden control of the batch that
    holds them was named correctly.
    """
    runs = load_runs()
    rmap = {r["run_id"]: r for r in runs}
    registry = load_models()
    by_run: dict[tuple[str, str], str] = {}
    model_ok: dict[str, bool] = {}
    batches: list[dict[str, Any]] = []
    for lf in label_files:
        labels = read_labels(lf)
        ctrl = check_controls(labels, runs)
        ok = bool(ctrl) and all(c["match"] for c in ctrl)
        batch_models = sorted({lb.model for lb in labels if lb.model != CONTROL})
        for lb in labels:
            if lb.model != CONTROL:
                by_run[(lb.model, lb.run_id)] = lb.label
        for bm in batch_models:
            model_ok[bm] = ok
        batches.append(
            {"file": paths.rel(lf), "models": batch_models, "hidden_controls": ctrl, "hidden_controls_all_correct": ok}
        )
    out: dict[str, Any] = {"label_batches": batches, "models": {}}
    for m in models:
        ctrl_ok = model_ok.get(m, False)
        doc = json.loads((paths.results_dir() / "scores" / f"{m}.json").read_text(encoding="utf-8"))
        scores = {x["run_id"]: x for x in doc["results"]}
        rows: list[dict[str, Any]] = []
        for r in runs:
            x = scores.get(r["run_id"], {"missing": True})
            cb = r["correct_box"]
            row: dict[str, Any] = {
                "run_id": r["run_id"],
                "test": r["test"],
                "category": r["category"],
                "expected": r["expected"],
                "correct_box": f"{cb['position']}/{cb['size']}/{cb['colour']}",
            }
            if x.get("missing"):
                row.update(ran=False, correct=False, strict=False)
                rows.append(row)
                continue
            c = dict(x["content"])
            if c["verdict"] == NEEDS_LABEL:
                lab = by_run.get((m, r["run_id"]), "")
                if lab:
                    c.update(
                        label=lab,
                        verdict="pass" if words_match(lab, str(r["expected"])) else "fail",
                        by="label" if ctrl_ok else "label (unverified: a hidden control failed)",
                    )
                else:
                    c.update(verdict="unlabelled", by="none")
            else:
                c["by"] = "code"
            correct = bool(x["right_box"] and c["verdict"] == "pass")
            row.update(
                ran=True,
                right_box=x["right_box"],
                box_shares=x["box_shares"],
                changed_boxes=x["changed_boxes"],
                content=c,
                scene_preserved=x["scene_preserved"],
                scene_top_mad=x["scene_top_mad"],
                scene_border_mad=x["scene_border_mad"],
                nothing_extra=x["nothing_extra"],
                extra_components=x["extra_components"],
                correct=correct,
                strict=bool(correct and x["scene_preserved"] and x["nothing_extra"]),
            )
            rows.append(row)
        ran = [r for r in rows if r["ran"]]
        per_cat = Counter(r["category"] for r in rows if r["correct"])
        per_test: dict[str, int] = defaultdict(int)
        for r in rows:
            per_test[r["test"]] += int(r["correct"])
        t33 = sum(v == 3 for v in per_test.values())
        t0 = sum(v == 0 for v in per_test.values())
        changed: dict[str, Counter[str]] = {"position": Counter(), "size": Counter(), "colour": Counter()}
        for r in ran:
            for b, s in zip(rmap[r["run_id"]]["layout"], r["box_shares"], strict=True):
                if s > BOX_SHARE:
                    for k, cnt in changed.items():
                        cnt[b[k]] += 1
        summary = {
            "endpoint": registry[m]["endpoint"],
            "ran": len(ran),
            "of": len(rows),
            "correct": sum(r["correct"] for r in rows),
            "strict_correct": sum(r["strict"] for r in rows),
            "right_box": sum(r.get("right_box", False) for r in rows),
            "content_pass": sum(r["ran"] and r["content"]["verdict"] == "pass" for r in rows),
            "content_by_label": sum(r["ran"] and r["content"]["by"].startswith("label") for r in rows),
            "content_unlabelled": sum(r["ran"] and r["content"]["verdict"] == "unlabelled" for r in rows),
            "per_category_of_9": {c: per_cat.get(c, 0) for c in CATEGORIES},
            "per_test": {t: per_test.get(t, 0) for t in TESTS},
            "tests_3_of_3": t33,
            "tests_some": len(TESTS) - t33 - t0,
            "tests_0_of_3": t0,
            "boxes_changed": {k: dict(sorted(v.items())) for k, v in changed.items()},
            "no_box_changed": sum(not r["changed_boxes"] for r in ran),
            "more_than_one_box_changed": sum(len(r["changed_boxes"]) > 1 for r in ran),
            "scene_preserved": sum(r["scene_preserved"] for r in ran),
            "nothing_extra": sum(r["nothing_extra"] for r in ran),
        }
        out["models"][m] = {"summary": summary, "runs": rows}
    return out


def write_results(models: list[str], label_files: list[Path]) -> dict[str, Any]:
    res = summarize(models, label_files)
    (paths.results_dir() / "results.json").write_text(
        json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return res


def results_table(res: dict[str, Any]) -> str:
    """The README results table, built from ``results/results.json``."""
    head = (
        "| Endpoint | Correct | Strict | Right box | Counting | People | Language | Space | Logic |\n"
        "|---|---|---|---|---|---|---|---|---|"
    )
    lines = [head]
    for d in res["models"].values():
        s = d["summary"]
        cats = " | ".join(str(s["per_category_of_9"][c]) for c in CATEGORIES)
        lines.append(
            f"| `{s['endpoint']}` | {s['correct']} of {s['of']} | {s['strict_correct']} of {s['of']} "
            f"| {s['right_box']} of {s['of']} | {cats} |"
        )
    return "\n".join(lines)
