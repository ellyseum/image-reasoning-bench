# outputs/

Model output images live here, one folder per model, named
`outputs/<model>/<run id>.png` (for example `outputs/my-model/C1-r1.png`).
Everything in this folder except this file is ignored by git.

The pilot's output images are not in the repository: the terms under which each
model's outputs may be redistributed have not been checked. The scores and labels
computed from them are in `results/`.

`irbench controls` writes its control images to `outputs/_controls/` and
`irbench crops` writes labelling crops to `outputs/_crops/`.
