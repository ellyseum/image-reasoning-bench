"""Command line: ``irbench <command>``. Every command runs offline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import paths


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="irbench", description="Image-model reasoning benchmark tools (offline).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("generate", help="draw data/inputs/*.png and write data/runs.json")
    sub.add_parser("controls", help="run the scorer controls; writes results/controls.json")
    p = sub.add_parser("score", help="score outputs/<model>/*.png; writes results/scores/<model>.json")
    p.add_argument("model")
    p.add_argument("--outputs", type=Path, help="folder holding <run id>.png (default outputs/<model>)")
    p = sub.add_parser("crops", help="write blind crops for labelling plus hidden controls")
    p.add_argument("models", nargs="+")
    p.add_argument("--out", type=Path, default=None, help="default outputs/_crops")
    p = sub.add_parser("merge-labels", help="turn a filled crop-labels.csv into a label file")
    p.add_argument("crop_dir", type=Path)
    p.add_argument("target", type=Path)
    p = sub.add_parser("summarize", help="combine scores and labels; writes results/results.json")
    p.add_argument("models", nargs="+")
    p.add_argument("--labels", type=Path, nargs="+", required=True, help="one or more label files")
    sub.add_parser("table", help="print the README results table from results/results.json")
    a = ap.parse_args(argv)

    if a.cmd == "generate":
        from .generate import write

        print(paths.rel(write()))
    elif a.cmd == "controls":
        from .score import write_controls

        out = write_controls()
        print("tolerance:", out["SCENE_TOL"], "| noise control:", out["noise_control"])
        print(
            "untouched input:",
            out["untouched_input"]["verdict"],
            f"({out['untouched_input']['right_box_failed']} of {out['untouched_input']['of']} fail right_box)",
        )
        print(
            "code-drawn answer:",
            out["drawn_answer"]["verdict"],
            f"({out['drawn_answer']['all_checks_pass']} of {out['drawn_answer']['of']} pass)",
        )
        neg = {k: v for k, v in out["negative_controls"].items() if k != "not_failed"}
        print("negative controls:", neg, "| not failed:", out["negative_controls"]["not_failed"])
        broken = (
            out["untouched_input"]["verdict"] != "PASS (all fail right_box)" or out["drawn_answer"]["verdict"] != "PASS"
        )
        return 1 if broken or out["negative_controls"]["not_failed"] else 0
    elif a.cmd == "score":
        from .score import score_model

        doc = score_model(a.model, a.outputs)
        print(a.model, "scored", sum(not x.get("missing") for x in doc["results"]), "of", len(doc["results"]))
    elif a.cmd == "crops":
        from .labels import prepare_crops

        print(prepare_crops(a.models, a.out or paths.root() / "outputs" / "_crops"))
    elif a.cmd == "merge-labels":
        from .labels import merge_crop_labels

        print(len(merge_crop_labels(a.crop_dir, a.target)), "labels written")
    elif a.cmd == "summarize":
        from .summarize import write_results

        res = write_results(a.models, a.labels)
        for b in res["label_batches"]:
            print(b["file"], "hidden controls all correct:", b["hidden_controls_all_correct"])
        print(json.dumps({m: d["summary"]["correct"] for m, d in res["models"].items()}))
    elif a.cmd == "table":
        from .summarize import results_table

        res = json.loads((paths.results_dir() / "results.json").read_text(encoding="utf-8"))
        print(results_table(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
