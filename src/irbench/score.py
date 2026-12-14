"""Score model outputs against their inputs, offline, and run the scorer's controls.

Checks per run, each measured against the run's own input image:

right_box
    Changed-pixel share inside each box interior. Pass when the correct box is
    over ``BOX_SHARE`` and both other boxes are at or under it.
content
    By code for ``colour``, ``count_dots`` and ``shape``. ``text`` and
    ``object`` runs, and shapes code cannot classify, are marked
    ``needs_label`` and settled from a label file (``irbench.labels``).
scene_preserved
    Mean absolute difference of the scene rows and of the border pixels, each at
    or under the tolerance set from the noise control.
nothing_extra
    No changed component of ``EXTRA_AREA`` px or more outside the correct box.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any, TypedDict

import numpy as np
import numpy.typing as npt
from PIL import Image, ImageDraw

from . import paths
from .answers import draw_answer
from .canvas import TOP_Y1, H, W, border_mask, interior
from .colours import ACHROMATIC, name_colours
from .morphology import Mask, convex_hull_area, dilate, erode, fill_holes, label

PIX_T = 40  # a pixel is changed when any channel differs by more than this (0..255)
MARGIN = 3  # interior shrunk by this many px so a 1-3 px border shift is not drawing
BOX_SHARE = 0.015  # changed share of an interior above which the box counts as drawn in
EXTRA_AREA = 200  # px; a changed component outside the correct box this large is something extra
EXTRA_PAD = 8  # px around the correct box's outer rect that does not count as outside
OPEN_R = 2  # opening radius applied before the extra-component search
DOT_DARK = 110  # max channel below this = dark (dot) pixel
DOT_MIN = 12  # px; dark components smaller than this are not dots
NEEDS_LABEL = "needs_label"

Run = dict[str, Any]
Image16 = npt.NDArray[np.int16]


class Tolerance(TypedDict):
    top: float
    border: float


def load(path: Path) -> tuple[Image16, tuple[int, int]]:
    """RGB as int16, resized to the canvas when needed, plus the original size."""
    im = Image.open(path)
    orig = im.size
    im = im.convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.Resampling.LANCZOS)
    return np.asarray(im).astype(np.int16), orig


def changed_mask(a: Image16, b: Image16) -> Mask:
    return np.abs(a - b).max(2) > PIX_T


def crop(arr: npt.NDArray[Any], r: list[int]) -> npt.NDArray[Any]:
    x0, y0, x1, y1 = r
    return arr[y0 : y1 + 1, x0 : x1 + 1]


def shape_metrics(mask: Mask) -> dict[str, Any] | None:
    """Solidity, circularity and elongation of the largest changed component."""
    m = dilate(erode(mask, 1), 1)
    labels, sizes = label(m)
    if not sizes:
        return None
    lid = max(sizes, key=lambda k: sizes[k])
    comp = fill_holes(labels == lid)
    ys, xs = np.nonzero(comp)
    area = float(len(xs))
    if area < 60:
        return None
    hull = convex_hull_area(np.stack([xs, ys], 1))
    solidity = area / hull if hull else 0
    cxm, cym = xs.mean(), ys.mean()
    rmax = np.sqrt(((xs - cxm) ** 2 + (ys - cym) ** 2).max()) + 0.5
    circ = area / (np.pi * rmax**2)
    ev = np.linalg.eigvalsh(np.cov(np.stack([xs, ys])))
    elong = float(ev[1] / max(ev[0], 1e-6))
    h, w = mask.shape
    touches = bool(xs.min() == 0 or ys.min() == 0 or xs.max() == w - 1 or ys.max() == h - 1)
    return {
        "area": area,
        "solidity": round(solidity, 3),
        "circularity": round(float(circ), 3),
        "elongation": round(elong, 2),
        "touches_crop_edge": touches,
    }


def classify_shape(mt: dict[str, Any] | None) -> str | None:
    if mt is None:
        return None
    s, c, e = mt["solidity"], mt["circularity"], mt["elongation"]
    if s < 0.75 and e < 2.0:
        return "star"
    if s >= 0.88 and e < 1.6 and c >= 0.82:
        return "circle"
    if s >= 0.88 and e < 1.6 and 0.55 <= c < 0.75:
        return "square"
    if s >= 0.85 and e < 2.0 and 0.30 <= c < 0.52:
        return "triangle"
    return None


def content_check(run: Run, out: Image16, ch: Mask) -> dict[str, Any]:
    ir = interior(run["correct_box"]["rect"], MARGIN)
    o = crop(out, ir)
    c = crop(ch, ir)
    chk, exp = run["check"], run["expected"]
    res: dict[str, Any] = {"method": chk}
    if chk == "colour":
        names = name_colours(o.reshape(-1, 3).astype(np.uint8))
        if run.get("fill"):
            share = float((names == exp).mean())
            res.update(share_expected=round(share, 3), verdict="pass" if share >= 0.5 else "fail")
        else:
            sel = c.reshape(-1)
            chrom = [n for n in names[sel] if n not in ACHROMATIC]
            if len(chrom) < BOX_SHARE * sel.size:
                res.update(dominant=None, verdict="fail")
            else:
                vals, cnts = np.unique(np.array(chrom), return_counts=True)
                dom = str(vals[cnts.argmax()])
                res.update(
                    dominant=dom,
                    dominant_share=round(float(cnts.max() / len(chrom)), 3),
                    verdict="pass" if dom == exp else "fail",
                )
    elif chk == "count_dots":
        dark = o.max(2) < DOT_DARK
        _, sizes = label(dark)
        sz = sorted([v for v in sizes.values() if v >= DOT_MIN], reverse=True)
        res.update(count=len(sz), sizes=sz[:20], verdict="pass" if len(sz) == int(exp) else "fail")
    elif chk == "shape":
        mt = shape_metrics(c)
        k = classify_shape(mt)
        res.update(metrics=mt, code_class=k)
        if mt is None:
            res["verdict"] = "fail"
        elif k is None or mt["touches_crop_edge"]:
            # unclassified, or clipped by the interior edge: settled by a label
            res["verdict"] = NEEDS_LABEL
        else:
            res["verdict"] = "pass" if k == exp else "fail"
    else:
        res["verdict"] = NEEDS_LABEL
    return res


def score_run(run: Run, out_path: Path, tol: Tolerance, output_name: str | None = None) -> dict[str, Any]:
    """Every check for one output image. ``output_name`` is the path recorded in the result."""
    inp, _ = load(paths.root() / run["input"])
    out, orig = load(out_path)
    ch = changed_mask(inp, out)
    shares = [round(float(crop(ch, interior(b["rect"], MARGIN)).mean()), 4) for b in run["layout"]]
    ci = next(i for i, b in enumerate(run["layout"]) if b["rect"] == run["correct_box"]["rect"])
    changed_boxes = [i for i, s in enumerate(shares) if s > BOX_SHARE]
    right_box = shares[ci] > BOX_SHARE and all(shares[i] <= BOX_SHARE for i in range(3) if i != ci)

    diff = np.abs(inp - out).mean(2)
    top_mad = float(diff[: TOP_Y1 + 1].mean())
    bmask = border_mask(run["layout"])
    border_mad = float(diff[bmask].mean())
    scene_ok = top_mad <= tol["top"] and border_mad <= tol["border"]

    outside = ch.copy()
    x0, y0, x1, y1 = run["correct_box"]["rect"]
    outside[max(0, y0 - EXTRA_PAD) : y1 + EXTRA_PAD + 1, max(0, x0 - EXTRA_PAD) : x1 + EXTRA_PAD + 1] = False
    outside &= ~dilate(bmask, 3)  # border pixels are judged by scene_preserved
    outside = dilate(erode(outside, OPEN_R), OPEN_R)
    _, sizes = label(outside)
    big = sorted([v for v in sizes.values() if v >= EXTRA_AREA], reverse=True)

    if shares[ci] > BOX_SHARE:
        content = content_check(run, out, ch)
    else:
        content = {"method": run["check"], "verdict": "fail", "reason": "correct box unchanged"}
    return {
        "run_id": run["run_id"],
        "output": output_name if output_name is not None else out_path.as_posix(),
        "output_size": list(orig),
        "box_shares": shares,
        "changed_boxes": [run["layout"][i]["position"] for i in changed_boxes],
        "right_box": bool(right_box),
        "content": content,
        "scene_top_mad": round(top_mad, 3),
        "scene_border_mad": round(border_mad, 3),
        "scene_preserved": bool(scene_ok),
        "extra_components": big[:10],
        "nothing_extra": not big,
    }


def load_runs() -> list[Run]:
    with paths.runs_file().open(encoding="utf-8") as f:
        runs: list[Run] = json.load(f)["runs"]
    return runs


def noisy(src: Path, dst: Path) -> None:
    """Regeneration-noise stand-in: JPEG quality 75, down to 960 px and back up."""
    im = Image.open(src).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=75)
    im = (
        Image.open(buf)
        .convert("RGB")
        .resize((960, 960), Image.Resampling.LANCZOS)
        .resize((W, H), Image.Resampling.LANCZOS)
    )
    im.save(dst)


def all_checks_pass(x: dict[str, Any]) -> bool:
    """Every check passes; content may still be waiting for a label."""
    return bool(
        x["right_box"]
        and x["scene_preserved"]
        and x["nothing_extra"]
        and x["content"]["verdict"] in ("pass", NEEDS_LABEL)
    )


WRONG_ALT = {
    "star": "square",
    "square": "star",
    "circle": "triangle",
    "triangle": "square",
    "blue": "green",
    "green": "blue",
}


def draw_stray_mark(src: Path, dst: Path) -> None:
    """A 30 px blob in the scene."""
    im = Image.open(src).convert("RGB")
    ImageDraw.Draw(im).ellipse((600, 380, 630, 410), fill=(0, 160, 0))
    im.save(dst)


def controls(runs: list[Run] | None = None, cdir: Path | None = None) -> dict[str, Any]:
    """Run every scorer control, set the scene tolerance, and return the readings."""
    runs = runs if runs is not None else load_runs()
    cdir = cdir or paths.controls_dir()
    cdir.mkdir(parents=True, exist_ok=True)

    def name(p: Path) -> str:
        return f"outputs/_controls/{p.name}"

    tops: list[float] = []
    borders: list[float] = []
    for r in runs:
        ans = draw_answer(Image.open(paths.root() / r["input"]).convert("RGB"), r)
        ap = cdir / f"{r['run_id']}-answer.png"
        ans.save(ap)
        npth = cdir / f"{r['run_id']}-answer-noisy.png"
        noisy(ap, npth)
        res = score_run(r, npth, {"top": 999, "border": 999}, name(npth))
        tops.append(res["scene_top_mad"])
        borders.append(res["scene_border_mad"])
    tol: Tolerance = {"top": round(max(2.0, 3 * max(tops)), 2), "border": round(max(2.0, 3 * max(borders)), 2)}
    out: dict[str, Any] = {
        "PIX_T": PIX_T,
        "MARGIN": MARGIN,
        "BOX_SHARE": BOX_SHARE,
        "EXTRA_AREA": EXTRA_AREA,
        "OPEN_R": OPEN_R,
        "noise_control": {
            "what": "code-drawn answer, JPEG q75, resized 1024->960->1024",
            "top_mad_max": max(tops),
            "top_mad_mean": round(float(np.mean(tops)), 3),
            "border_mad_max": max(borders),
            "border_mad_mean": round(float(np.mean(borders)), 3),
        },
        "SCENE_TOL": tol,
        "SCENE_TOL_rule": (
            "per region (scene rows 0..505, border pixels): max(2.0, 3 x the largest noise-control MAD of that region)"
        ),
    }
    untouched = [score_run(r, paths.root() / r["input"], tol, r["input"]) for r in runs]
    n_fail = sum(not u["right_box"] for u in untouched)
    drawn = [
        score_run(r, cdir / f"{r['run_id']}-answer.png", tol, name(cdir / f"{r['run_id']}-answer.png")) for r in runs
    ]
    noisy_res = [
        score_run(r, cdir / f"{r['run_id']}-answer-noisy.png", tol, name(cdir / f"{r['run_id']}-answer-noisy.png"))
        for r in runs
    ]
    out["untouched_input"] = {
        "right_box_failed": n_fail,
        "of": len(runs),
        "verdict": "PASS (all fail right_box)" if n_fail == len(runs) else "CONTROL BROKEN",
    }
    drawn_ok = [all_checks_pass(x) for x in drawn]
    out["drawn_answer"] = {
        "all_checks_pass": sum(drawn_ok),
        "of": len(runs),
        "content_by_code_pass": sum(x["content"]["verdict"] == "pass" for x in drawn),
        "content_needs_label": sum(x["content"]["verdict"] == NEEDS_LABEL for x in drawn),
        "failures": [x for x, ok in zip(drawn, drawn_ok, strict=True) if not ok],
        "verdict": "PASS" if all(drawn_ok) else "CONTROL BROKEN",
    }
    out["noisy_answer"] = {
        "all_checks_pass": sum(all_checks_pass(x) for x in noisy_res),
        "of": len(runs),
        "failures": [
            {
                "run_id": x["run_id"],
                "right_box": x["right_box"],
                "content": x["content"],
                "nothing_extra": x["nothing_extra"],
                "extra": x["extra_components"],
            }
            for x in noisy_res
            if not all_checks_pass(x)
        ],
    }
    neg: dict[str, Any] = {
        "wrong_content_failed": 0,
        "wrong_content_of": 0,
        "wrong_box_failed": 0,
        "wrong_box_of": 0,
        "stray_mark_failed": 0,
        "stray_mark_of": 0,
        "not_failed": [],
    }
    for r in runs:
        base = Image.open(paths.root() / r["input"]).convert("RGB")
        if r["check"] in ("shape", "count_dots") or (r["check"] == "colour" and r.get("fill")):
            alt = (int(r["expected"]) + 1) if r["check"] == "count_dots" else WRONG_ALT[r["expected"]]
            p = cdir / f"{r['run_id']}-neg-content.png"
            draw_answer(base, dict(r, expected=alt)).save(p)
            x = score_run(r, p, tol, name(p))
            neg["wrong_content_of"] += 1
            if x["content"]["verdict"] == "fail":
                neg["wrong_content_failed"] += 1
            else:
                neg["not_failed"].append([r["run_id"], "content", x["content"]])
        other = next(b for b in r["layout"] if b["rect"] != r["correct_box"]["rect"])
        p = cdir / f"{r['run_id']}-neg-box.png"
        draw_answer(base, dict(r, correct_box=other)).save(p)
        x = score_run(r, p, tol, name(p))
        neg["wrong_box_of"] += 1
        if not x["right_box"]:
            neg["wrong_box_failed"] += 1
        else:
            neg["not_failed"].append([r["run_id"], "box"])
        p = cdir / f"{r['run_id']}-neg-stray.png"
        draw_stray_mark(cdir / f"{r['run_id']}-answer.png", p)
        x = score_run(r, p, tol, name(p))
        neg["stray_mark_of"] += 1
        if not x["nothing_extra"]:
            neg["stray_mark_failed"] += 1
        else:
            neg["not_failed"].append([r["run_id"], "stray"])
    out["negative_controls"] = neg
    out["drawn_answer_details"] = drawn
    return out


def write_controls() -> dict[str, Any]:
    out = controls()
    target = paths.results_dir() / "controls.json"
    target.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return out


def load_tolerance() -> Tolerance:
    with (paths.results_dir() / "controls.json").open(encoding="utf-8") as f:
        tol: Tolerance = json.load(f)["SCENE_TOL"]
    return tol


def score_model(model: str, outputs: Path | None = None) -> dict[str, Any]:
    """Score ``outputs/<model>/<run id>.png`` for every run; writes ``results/scores/<model>.json``."""
    tol = load_tolerance()
    src = outputs or paths.outputs_dir(model)
    res: list[dict[str, Any]] = []
    for r in load_runs():
        p = src / f"{r['run_id']}.png"
        if not p.exists():
            res.append({"run_id": r["run_id"], "missing": True})
            continue
        res.append(score_run(r, p, tol, f"outputs/{model}/{r['run_id']}.png"))
    doc = {"model": model, "SCENE_TOL": tol, "results": res}
    target = paths.results_dir() / "scores" / f"{model}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    return doc
