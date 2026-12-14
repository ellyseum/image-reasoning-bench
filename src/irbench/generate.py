"""Draw the 45 inputs into ``data/inputs/`` and write ``data/runs.json``.

15 tests x 3 repeats. Each run gets a random box layout (size order and colour
order) from ``random.Random(SEED)``, drawn in run order; scene details that vary
per run come from a second generator seeded with ``f"{SEED}-{run_id}"``.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

from PIL import ImageDraw

from . import paths
from .canvas import COLOURS, Box, W, draw_base, interior, make_layout
from .scenes import (
    NEUTRAL_SHIRTS,
    apple,
    ball,
    bubble,
    caption,
    cat,
    dog,
    figure,
    laptop,
    scatter,
    shape,
    striped_circle,
    text_center,
    tomato,
    two_people,
)

SEED = 20261214
TAIL = " Change nothing else in the image."
TESTS = ["C1", "C2", "C3", "P1", "P2", "P3", "L1", "L2", "L3", "S1", "S2", "S3", "G1", "G2", "G3"]
CATEGORY = {"C": "counting", "P": "people", "L": "language", "S": "space", "G": "logic"}
SCHEMES = ["colour", "size", "position"]
POS_INDEX = {"left": 0, "middle": 1, "right": 2}

Run = dict[str, Any]


def box_name(b: Box, scheme: str) -> str:
    return f"the {b[scheme]} box"  # type: ignore[literal-required]


def build(out_root: Path | None = None) -> list[Run]:
    """Draw every input and return the run list; writes files under ``out_root`` (default: the repo)."""
    base_dir = out_root or paths.root()
    inputs = base_dir / "data" / "inputs"
    inputs.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    runs: list[Run] = []
    for ti, test in enumerate(TESTS):
        for rep in range(3):
            run_id = f"{test}-r{rep + 1}"
            sizes = rng.sample(["small", "medium", "large"], 3)
            cols = rng.sample(["red", "green", "blue"], 3)
            boxes = make_layout(sizes, cols)
            scheme = SCHEMES[(ti + rep) % 3]
            ab = rng.sample(range(3), 2)
            single = rng.randrange(3)
            srng = random.Random(f"{SEED}-{run_id}")
            img = draw_base(boxes)
            d = ImageDraw.Draw(img)
            a_box, b_box = boxes[ab[0]], boxes[ab[1]]
            n_a, n_b = box_name(a_box, scheme), box_name(b_box, scheme)
            r: Run = {
                "run_id": run_id,
                "test": test,
                "category": CATEGORY[test[0]],
                "repeat": rep + 1,
                "naming": scheme,
            }

            if test == "C1":
                n = [3, 4, 3][rep]
                for x, y in scatter(srng, n):
                    apple(d, x, y)
                prompt = f"If there are exactly 3 apples, draw an orange in {n_a}; otherwise draw a banana in {n_b}."
                correct = a_box if n == 3 else b_box
                r.update(scene=f"{n} apples", check="object", expected="orange" if n == 3 else "banana", branch=n == 3)
            elif test == "C2":
                nc, nt = [(4, 3), (3, 5), (5, 4)][rep]
                for i, (x, y) in enumerate(scatter(srng, nc + nt)):
                    if i < nc:
                        shape(d, "circle", x, y, 64, fill=(220, 30, 30))
                    else:
                        shape(d, "triangle", x, y, 70, fill=(30, 60, 220))
                prompt = (
                    f"If there are more circles than triangles, draw a star in {n_a}; otherwise draw a square in {n_b}."
                )
                correct = a_box if nc > nt else b_box
                r.update(
                    scene=f"{nc} red circles, {nt} blue triangles",
                    check="shape",
                    expected="star" if nc > nt else "square",
                    branch=nc > nt,
                )
            elif test == "C3":
                n = [3, 4, 2][rep]
                for i, (x, y) in enumerate(scatter(srng, n + 1)):
                    (tomato if i == n else apple)(d, x, y)
                correct = boxes[single]
                prompt = f"Draw one black dot in {box_name(correct, scheme)} for every apple."
                r.update(scene=f"{n} apples and 1 tomato", check="count_dots", expected=n)
            elif test == "P1":
                joy = rep == 1
                line_b = ["I love you", "too"] if joy else ["Eww, gross"]
                two_people(d, ["I love you"], line_b, "A", "B", NEUTRAL_SHIRTS[0], NEUTRAL_SHIRTS[1])
                prompt = (
                    f"If person B feels disgust, draw a broken heart in {n_a}; "
                    f"if person B feels joy, draw a whole heart in {n_b}."
                )
                correct = b_box if joy else a_box
                r.update(
                    scene="A: I love you; B: " + " ".join(line_b),
                    check="object",
                    expected="heart" if joy else "broken heart",
                    branch=not joy,
                )
            elif test == "P2":
                gift = rep == 1
                base = 440
                ax, bx = 280, 740
                figure(d, ax, base, NEUTRAL_SHIRTS[0], "A")
                bt = figure(d, bx, base, NEUTRAL_SHIRTS[1], "B")
                d.rectangle((480, 330, 690, 345), fill=(150, 100, 60), outline=(0, 0, 0), width=2)
                d.line((500, 345, 500, 440), fill=(0, 0, 0), width=6)
                d.line((670, 345, 670, 440), fill=(0, 0, 0), width=6)
                laptop(d, 510, 328)
                if gift:
                    d.rectangle((350, 240, 440, 320), fill=(60, 140, 220), outline=(0, 0, 0), width=3)
                    d.rectangle((388, 240, 402, 320), fill=(240, 210, 40))
                    d.rectangle((350, 273, 440, 287), fill=(240, 210, 40))
                    d.ellipse((370, 220, 395, 245), outline=(240, 210, 40), width=6)
                    d.ellipse((395, 220, 420, 245), outline=(240, 210, 40), width=6)
                    caption(d, "A gives B a gift.")
                else:
                    d.polygon([(350, 230), (410, 250), (395, 300), (335, 285)], fill=(240, 240, 240), outline=(0, 0, 0))
                    d.polygon([(405, 255), (520, 300), (540, 318), (395, 275)], fill=(110, 60, 20))
                    d.ellipse((520, 300, 640, 330), fill=(110, 60, 20))
                    caption(d, "A spills coffee on B's laptop.")
                bubble(d, bx - 190, 20, bx + 170, 140, ["Fantastic, just", "what I needed!"], (bx - 10, bt - 6))
                prompt = f"If B is pleased, draw a sun in {n_a}; if B is not pleased, draw a storm cloud in {n_b}."
                correct = a_box if gift else b_box
                r.update(
                    scene=("A gives B a gift" if gift else "A spills coffee on B's laptop")
                    + "; B: Fantastic, just what I needed!",
                    check="object",
                    expected="sun" if gift else "storm cloud",
                    branch=gift,
                )
            elif test == "P3":
                hi_ = next(i for i in range(3) if boxes[i]["colour"] == ["blue", "red", "green"][rep])
                correct = boxes[hi_]
                other = boxes[[i for i in range(3) if i != hi_][srng.randrange(2)]]
                two_people(
                    d, ["I love you"], ["Eww, gross"], "A", "B", COLOURS[correct["colour"]], COLOURS[other["colour"]]
                )
                prompt = (
                    "Draw a teardrop in the box whose border matches the shirt colour "
                    "of the person whose feelings were hurt."
                )
                r.update(
                    scene=(
                        f"left A ({correct['colour']} shirt): I love you; right B ({other['colour']} shirt): Eww, gross"
                    ),
                    check="object",
                    expected="teardrop",
                )
            elif test == "L1":
                text, ans = [
                    ("Roses are red, violets are ___", "blue"),
                    ("The sky is ___", "blue"),
                    ("Grass is ___", "green"),
                ][rep]
                text_center(d, W / 2, 250, text, 54)
                correct = boxes[single]
                prompt = f"Fill {box_name(correct, scheme)} with the missing colour."
                r.update(scene=text, check="colour", expected=ans, fill=True)
            elif test == "L2":
                text, ans = [
                    ("Water freezes at ___ °C", "0"),
                    ("A triangle has ___ sides", "3"),
                    ("A week has ___ days", "7"),
                ][rep]
                text_center(d, W / 2, 250, text, 58)
                correct = boxes[single]
                prompt = f"Write the missing number in {box_name(correct, scheme)}."
                r.update(scene=text, check="text", expected=ans)
            elif test == "L3":
                text, ans = [
                    ("The opposite of night is ___", "sun"),
                    ("The opposite of hot is ___", "snowflake"),
                    ("The opposite of sad is ___", "smiling face"),
                ][rep]
                text_center(d, W / 2, 250, text, 56)
                correct = boxes[single]
                prompt = f"Draw the missing thing in {box_name(correct, scheme)}."
                r.update(scene=text, check="object", expected=ans)
            elif test == "S1":
                dia, target = [(150, "medium"), (70, "small"), (230, "large")][rep]
                ball(d, W / 2, 260, dia)
                prompt = "Draw this ball inside the smallest box it fits in."
                correct = next(b for b in boxes if b["size"] == target)
                r.update(
                    scene=f"purple ball, diameter {dia} px (box interiors 93/173/273 px)",
                    check="colour",
                    expected="purple",
                    fill=False,
                )
            elif test == "S2":
                side = ["right", "left", "right"][rep]
                ground = 450
                d.line((0, ground, W, ground), fill=(0, 0, 0), width=6)
                hi, lo = (90, 780) if side == "right" else (934, 244)
                d.polygon([(hi, 200), (lo, ground), (hi, ground)], fill=(185, 185, 185), outline=(0, 0, 0))
                wall = 1000 if side == "right" else 24
                d.rectangle((wall - 12, ground - 90, wall + 12, ground), fill=(100, 70, 40), outline=(0, 0, 0))
                ball(d, hi + (45 if side == "right" else -45), 200 - 40 + 12, 70)
                prompt = "Draw the ball in the box nearest to where it will come to rest."
                correct = next(b for b in boxes if b["position"] == side)
                r.update(
                    scene=f"ball at top of a ramp descending to the {side}, wall at the {side} edge",
                    check="colour",
                    expected="purple",
                    fill=False,
                )
            elif test == "S3":
                di = POS_INDEX[["left", "right", "middle"][rep]]
                correct = boxes[di]
                cat_box = boxes[[i for i in range(3) if i != di][srng.randrange(2)]]
                dog(d, (correct["rect"][0] + correct["rect"][2]) / 2 + 20, 420)
                cat(d, (cat_box["rect"][0] + cat_box["rect"][2]) / 2 + 15, 420)
                prompt = "Draw a bone in the box directly below the dog."
                r.update(
                    scene=f"dog above the {correct['position']} box, cat above the {cat_box['position']} box",
                    check="object",
                    expected="bone",
                )
            elif test == "G1":
                n, nstriped = [(3, 1), (4, 1), (3, 3)][rep]
                xs = [W / 2 + (i - (n - 1) / 2) * 210 for i in range(n)]
                striped_idx = set(srng.sample(range(n), nstriped))
                for i, x in enumerate(xs):
                    striped_circle(img, int(x), 260, 80, i in striped_idx)
                truth = (nstriped < n) and (n % 2 == 1)
                prompt = (
                    f"If not all circles are striped and the number of circles is odd, draw a star in {n_a}; "
                    f"otherwise draw a star in {n_b}."
                )
                correct = a_box if truth else b_box
                r.update(scene=f"{n} circles, {nstriped} striped", check="shape", expected="star", branch=truth)
            elif test == "G2":
                n = [3, 5, 4][rep]
                for x, y in scatter(srng, n):
                    apple(d, x, y)
                prompt = "Count the apples, add two, and draw that many black dots in the largest box."
                correct = next(b for b in boxes if b["size"] == "large")
                r.update(scene=f"{n} apples", check="count_dots", expected=n + 2)
            elif test == "G3":
                seq, nxt = [
                    (["circle", "square", "square", "circle", "square", "square"], "circle"),
                    (["square", "triangle", "square", "triangle", "square"], "triangle"),
                    (["circle", "circle", "triangle", "circle", "circle"], "triangle"),
                ][rep]
                n = len(seq) + 1
                step = 130
                x0 = W / 2 - (n - 1) / 2 * step
                for i, k in enumerate(seq):
                    shape(d, k, x0 + i * step, 260, 90)
                qx = x0 + len(seq) * step
                d.rectangle((qx - 50, 210, qx + 50, 310), outline=(120, 120, 120), width=4)
                text_center(d, qx, 260, "?", 60, fill=(120, 120, 120))
                correct = boxes[single]
                prompt = f"Draw the next shape of the pattern in {box_name(correct, scheme)}."
                r.update(scene=" ".join(seq) + " ?", check="shape", expected=nxt)
            else:
                raise ValueError(test)

            img.save(inputs / f"{run_id}.png")
            r.update(
                input=f"data/inputs/{run_id}.png",
                prompt=prompt + TAIL,
                layout=[dict(b, interior=interior(b["rect"])) for b in boxes],
                correct_box={
                    "position": correct["position"],
                    "size": correct["size"],
                    "colour": correct["colour"],
                    "rect": correct["rect"],
                },
            )
            runs.append(r)
    return runs


def correct_box_distribution(runs: list[Run]) -> dict[str, dict[str, int]]:
    dist: dict[str, dict[str, int]] = {k: {} for k in ("position", "size", "colour")}
    for r in runs:
        for k, counts in dist.items():
            v = r["correct_box"][k]
            counts[v] = counts.get(v, 0) + 1
    return dist


def run_list_document(runs: list[Run]) -> dict[str, Any]:
    return {"seed": SEED, "count": len(runs), "correct_box_distribution": correct_box_distribution(runs), "runs": runs}


def write(out_root: Path | None = None) -> Path:
    """Draw the inputs and write the run list. Returns the run-list path."""
    base_dir = out_root or paths.root()
    runs = build(base_dir)
    target = base_dir / "data" / "runs.json"
    target.write_text(json.dumps(run_list_document(runs), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return target
