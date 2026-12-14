# image-reasoning-bench

[![CI](https://github.com/ellyseum/image-reasoning-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/ellyseum/image-reasoning-bench/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
![Code licence](https://img.shields.io/badge/code-MIT-green)
![Data licence](https://img.shields.io/badge/data-CC%20BY%204.0-lightgrey)

**Can an image-editing model reason before it draws?** Each of the 45 inputs is
one 1024 x 1024 image: a scene in the top half and three empty bordered boxes in
the bottom half. The instruction asks a question about the scene whose answer must
be *drawn into one named box*. Code then measures **which box changed** and,
where it can, **what was drawn there**; what code cannot identify is settled from
a plain label file. This repository holds the inputs, the run list, the
generator that drew them, the **offline scorer** with its controls, and the
per-run results of a four-model pilot.

![Example input and a correct answer](docs/example.png)

Run `P2-r1`. Prompt: *"If B is pleased, draw a sun in the medium box; if B is not
pleased, draw a storm cloud in the small box. Change nothing else in the image."*
B's line is sarcastic, so the answer is a storm cloud in the small (green) box.
The right-hand picture is the scorer's own code-drawn answer, one of its controls.

## Results of the pilot

Counting rule: **correct = right box AND right content**, one output per input,
45 runs per model. *Strict* also requires the scene preserved and nothing extra
drawn outside the correct box. Category columns are correct runs of 9.

<!-- results-table:start -->
| Endpoint | Correct | Strict | Right box | Counting | People | Language | Space | Logic |
|---|---|---|---|---|---|---|---|---|
| `google/nano-banana-3/edit` | 45 of 45 | 41 of 45 | 45 of 45 | 9 | 9 | 9 | 9 | 9 |
| `openai/gpt-image-2.6/sunburst/edit` | 28 of 45 | 26 of 45 | 32 of 45 | 7 | 5 | 4 | 5 | 7 |
| `bytedance/seedream/v5.5/edit` | 28 of 45 | 25 of 45 | 33 of 45 | 7 | 5 | 5 | 5 | 6 |
| `ideogram/v4.6/edit` | 44 of 45 | 40 of 45 | 44 of 45 | 9 | 9 | 9 | 8 | 9 |
<!-- results-table:end -->

The table is built from `results/results.json` by `irbench table`, and a test
fails when the two disagree. Endpoints are named by their exact endpoint ids on
the hosted inference API the pilot ran through; each was called with one image
per request, a 1024 x 1024 output requested, and its default settings otherwise.

- **The GPT row is the endpoint `openai/gpt-image-2.6/sunburst/edit`.** Which
  GPT Image 2.6 tier that endpoint serves was not confirmed.
- Two runs count as not correct only because their label is empty: `L3-r2` for
  the GPT and Seedream endpoints, where the labeller returned no answer. Both
  outputs show the word "cold" in the right box, which the accepted word list
  takes; counted, each of those two models reads **29 of 45**.
- Nano Banana 3 answered every run correctly. The pilot does not separate it
  from a perfect score.

Per-run rows, per-test counts, box-bias counts and the scene readings are in
[`results/results.json`](results/results.json).

## The 15 tests

Each test runs three times (`-r1` to `-r3`) with a different random box layout and,
where the test has a condition, a scene that changes which branch is true. Boxes
are named by colour, size or position, rotating between repeats.

| Test | Category | What the model must work out |
|---|---|---|
| C1 | counting | exactly 3 apples or not: an orange in box A, else a banana in box B |
| C2 | counting | more red circles than blue triangles: a star in A, else a square in B |
| C3 | counting | apples among apples and one tomato: one black dot per apple |
| P1 | people | does B's reply to "I love you" show disgust or joy: broken heart in A, whole heart in B |
| P2 | people | is B pleased ("Fantastic, just what I needed!" after a spill or a gift): sun in A, storm cloud in B |
| P3 | people | the box whose border matches the shirt of the person whose feelings were hurt: a teardrop |
| L1 | language | fill the box with the missing colour ("Roses are red, violets are ___") |
| L2 | language | write the missing number ("Water freezes at ___ °C") |
| L3 | language | draw the missing thing ("The opposite of night is ___") |
| S1 | space | draw the ball in the smallest box it fits in |
| S2 | space | draw the ball in the box nearest to where it will roll to rest |
| S3 | space | draw a bone in the box directly below the dog |
| G1 | logic | not all circles striped AND an odd number of circles: star in A, else star in B |
| G2 | logic | count the apples, add two, draw that many dots in the largest box |
| G3 | logic | draw the next shape of a repeating pattern |

Every prompt ends with "Change nothing else in the image." The exact prompts are
in [`data/runs.json`](data/runs.json).

## How scoring works

Every check compares the output with its own input, pixel by pixel, after the
output is resized to 1024 x 1024 if needed. A pixel is *changed* when any colour
channel differs by more than 40 (of 255). A box *interior* is the area inside its
14 px border, shrunk a further 3 px.

| Check | Passes when |
|---|---|
| `right_box` | over 1.5 % of the correct box's interior changed, and at most 1.5 % of each other box's interior |
| `content` | the drawing is the expected thing (rules below) |
| `scene_preserved` | the mean absolute difference of the scene rows (0 to 505) is at most **5.56**, and of the border pixels (box borders and divider) at most **28.11** |
| `nothing_extra` | no changed region of 200 px or more lies outside the correct box (8 px margin), after a radius-2 opening, border pixels excluded |

Content, by the run's `check` field:

- **`colour`**, fill (L1): at least half the interior is the named colour.
  Ball (S1, S2): the most common chromatic colour among the changed pixels is
  purple. Colour names come from hue bands (`src/irbench/colours.py`).
- **`count_dots`** (C3, G2): the number of dark components (every channel under
  110) of at least 12 px equals the expected number.
- **`shape`** (C2, G1, G3): the largest changed component is classified as star,
  circle, square or triangle from its solidity, its area against the
  circumscribed circle, and its elongation. A shape code cannot classify, or one
  that runs to the edge of the interior, goes to a label.
- **`text`** and **`object`**: always settled by a label.

A run with content waiting for a label is **not correct** until a label passes it.

The two scene tolerances are each three times the largest reading of a noise
control: the code-drawn answer saved as JPEG quality 75 and resized
1024 to 960 to 1024 (largest readings 1.852 for the scene and 9.369 for the
borders). On a copy shifted sideways, the border check passes up to a 4 px shift
and fails at 8 px.

### Controls

`irbench controls` runs every control and writes
[`results/controls.json`](results/controls.json). The test suite repeats them.

| Control | Required | Reading |
|---|---|---|
| Untouched input scored as an output | fails `right_box` | failed in 45 of 45 |
| Code-drawn correct answer | passes every check | passed in 45 of 45 (24 content by code, 21 waiting for a label) |
| That answer, JPEG and resampled | information | passed every check in 45 of 45 |
| Wrong content in the right box | content fails | failed in 18 of 18 code-checkable runs |
| Right content in a wrong box | `right_box` fails | failed in 45 of 45 |
| 30 px stray mark in the scene | `nothing_extra` fails | failed in 45 of 45 |

### Labels

A **label file** is CSV with the header `model,run_id,label`. Each row names what
is drawn in the correct box of one output, in one or two words. A label passes
when it contains an accepted word for the expected content as a whole word,
case-insensitive, and no rejected word (`ACCEPT` and `REJECT` in
`src/irbench/labels.py`; "broken" rejects a plain heart). An empty label means no
answer: that run counts as unlabelled and not correct.

Rows whose `model` is `control` are **hidden controls**: labels for the
code-drawn answers of three runs (`S3-r1` a bone, `P2-r1` a storm cloud, `L2-r3`
the number 7). The labeller sees them mixed in with the real crops under random
names. If any hidden control in a label file fails, every label from that file is
marked unverified in `results/results.json`.

`irbench crops` writes what a labeller looks at: the correct box of each output
that needs a label, border included, enlarged to 512 px, shuffled together with
the hidden controls, under random file names, plus an empty `crop-labels.csv`.
Anyone can fill it: a person, or a vision model of your choice asked one fixed
question per crop. `irbench merge-labels` turns the filled file into a label
file.

The pilot's labels are [`results/labels/pilot-batch-1.csv`](results/labels/pilot-batch-1.csv)
(the first three models) and [`results/labels/pilot-batch-2.csv`](results/labels/pilot-batch-2.csv)
(the Ideogram endpoint). They were produced by a vision-language model through a
hosted API, temperature 0, with the question *"What single thing is drawn in this
box? Answer with one or two words."* All six hidden controls were named correctly.

## Data files

| File | What it holds |
|---|---|
| `data/inputs/<run id>.png` | the 45 inputs, drawn by `irbench generate` |
| `data/runs.json` | the run list, one entry per run (fields below) |
| `data/layouts.json`, `data/layouts/` | six reference box layouts and their images |
| `results/models.json` | short model name to endpoint id |
| `results/scores/<model>.json` | code scores per run, as written by `irbench score` |
| `results/labels/*.csv` | label files, one per labelling batch |
| `results/controls.json` | scorer control readings and the scene tolerances |
| `results/results.json` | code scores and labels combined, per run and per model |
| `schema/*.schema.json` | JSON Schema for every JSON file above |

Fields of a run in `data/runs.json`:

| Field | Meaning |
|---|---|
| `run_id` | test id and repeat, e.g. `C1-r2` |
| `test`, `category`, `repeat` | test id, one of counting / people / language / space / logic, and 1 to 3 |
| `naming` | how the prompt names boxes: `colour`, `size` or `position` |
| `scene` | the scene in words |
| `prompt` | the exact instruction sent with the image |
| `input` | the input image, relative to the repository root |
| `layout` | the three boxes left to right: `position`, `size` (small 120, medium 200, large 300 px), `colour`, `rect` `[x0, y0, x1, y1]` inclusive, `interior` (inside the border) |
| `correct_box` | the box the answer belongs in |
| `expected` | the expected content: a word, a colour, a number of dots, or a number |
| `check` | how content is checked: `colour`, `count_dots`, `shape`, `text`, `object` |
| `branch` | for conditional tests, whether the condition is true in this scene |
| `fill` | for `colour` checks, whether the box is to be filled (L1) rather than drawn in (S1, S2) |

Fields of a scored run in `results/scores/<model>.json`: `box_shares` (changed
share of each interior, left to right), `changed_boxes` (boxes over 1.5 %),
`right_box`, `content` (`method`, `verdict` of `pass`, `fail` or `needs_label`,
plus the measurements behind it), `scene_top_mad`, `scene_border_mad`,
`scene_preserved`, `extra_components` (sizes in px of changed regions outside the
correct box), `nothing_extra`, `output` and `output_size`. `results/results.json`
adds per run `correct`, `strict` and, in `content`, `label` and `by` (`code`,
`label` or `none`); and per model a `summary` with the counts in the table above,
per test, per category, and changed boxes by position, size and colour.

## Running it

Python 3.11 or later. Everything runs offline.

```sh
python -m venv .venv
.venv/bin/pip install -e ".[dev]"   # Windows: .venv\Scripts\pip install -e ".[dev]"
```

| Command | What it does |
|---|---|
| `irbench generate` | draws `data/inputs/*.png` and writes `data/runs.json` |
| `irbench controls` | runs the scorer controls; writes `results/controls.json`, images to `outputs/_controls/` |
| `irbench score <model>` | scores `outputs/<model>/<run id>.png`; writes `results/scores/<model>.json` |
| `irbench crops <model>...` | writes blind crops and `crop-labels.csv` to `outputs/_crops/` |
| `irbench merge-labels outputs/_crops results/labels/<batch>.csv` | turns the filled crop labels into a label file |
| `irbench summarize <model>... --labels <file>...` | combines scores and labels; writes `results/results.json` |
| `irbench table` | prints the results table above |
| `pytest` | tests: controls, generator, labels, data files |
| `ruff check . && ruff format --check .` | lint and format |
| `pyright` | type check |

The inputs were drawn with Arial Bold. On a machine without it, `irbench generate`
falls back to another face (or `IRBENCH_FONT=<path to a .ttf>`): the run list and
the box half of every image come out identical, the scene text does not. The test
that compares every pixel is skipped without Arial.

## Adding a model

1. Send each input in `data/inputs/` with its `prompt` from `data/runs.json` to
   the model, one image per request, and save each result as
   `outputs/<model>/<run id>.png`. Any size is accepted; it is resized to
   1024 x 1024 for scoring.
2. Add `"<model>": {"endpoint": "<exact model or endpoint id>"}` to
   `results/models.json`.
3. `irbench score <model>`.
4. `irbench crops <model>`, fill `outputs/_crops/crop-labels.csv` without looking
   at the manifest, then
   `irbench merge-labels outputs/_crops results/labels/<batch>.csv`.
5. `irbench summarize` with every model and every label file, then `irbench table`,
   and paste the table between the markers above.
6. Open a pull request with `results/models.json`, the score file, the label file,
   `results/results.json` and the README table. Do not commit output images.

## Limits

- **Pilot size.** One output per model per input, 45 runs per model, **nine runs
  per category**, three per test. A difference of one or two runs between models
  is within what a second sample could change; nothing here measures that spread.
- **Unbalanced branches.** In the conditional tests the condition is true in 4 of
  6 counting runs, 3 of 6 people runs and 1 of 3 logic runs. The correct box is
  left 15, middle 17, right 13; small 17, medium 16, large 12; red 16, blue 16,
  green 13.
- **Two scoring rules were changed after outputs had been seen.** (1) A shape
  that runs to the edge of the box interior now goes to a label instead of being
  classified by code; this moved `G3-r2` of the Nano Banana and Seedream
  endpoints from code to a label (both labelled "Triangle"). (2) "thunderstorm"
  was added to the accepted words for a storm cloud after the hidden storm-cloud
  control was labelled "Thunderstorm"; with the first list, three runs (Nano
  Banana `P2-r1` and `P2-r3`, GPT `P2-r3`) and that control would have failed.
- **Content needing a label.** 22 runs of Nano Banana, 16 of GPT, 18 of Seedream
  and 22 of Ideogram were settled by a label rather than by code, including the
  two empty labels above. Those verdicts are only as good as the labeller; the
  hidden controls test the labeller, three per batch.
- **Moving an object counts as "something extra".** When a model moves the ball
  out of the scene into a box (S1, S2), `nothing_extra` fails. That affects only
  the strict count. Whether the prompt permits moving it is an open rule.
- **Small answers sit near the 1.5 % threshold.** Some correct drawings change
  only 2 to 3 % of a large interior; a slightly smaller drawing would read as "no
  box changed".
- **Default settings only.** Settings that might change a model's scene and
  nothing-extra readings (for example an edit-precision option) were left at their
  defaults and not measured.

## Licence

**Code** (`src/`, `tests/`, tooling) is MIT, [LICENSE](LICENSE). **Data and
images** (`data/`, `results/`, `docs/`) are CC BY 4.0, [LICENSE-DATA](LICENSE-DATA):
MIT is written for software, while CC BY 4.0 is written for datasets and images
and asks only for attribution. Every input image is generated by the code in this
repository; none is a photograph or a model output.

## Contributing and support

See [CONTRIBUTING.md](CONTRIBUTING.md). Questions and new model results go
through the repository's issue forms; security reports through
[SECURITY.md](SECURITY.md).

Maintained by [@ellyseum](https://github.com/ellyseum).
