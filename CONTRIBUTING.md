# Contributing

Thanks for helping. Two kinds of contribution fit this repository: **results for
another model**, and **fixes or improvements to the generator, scorer and data
checks**.

## Before you open a pull request

Run the same checks CI runs:

```sh
pip install -e ".[dev]"
ruff check . && ruff format --check .
pyright
pytest
npm ci
npx markdownlint-cli2
```

CI runs each of these on every push and pull request; a pull request merges only
when they pass.

## Commits and branches

- Branch from `main` as `<type>/<short-slug>`, for example `feat/new-model-results`.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/)
  (`feat:`, `fix:`, `docs:`, `test:`, `chore:` ...). `npm ci` installs a
  commit-msg hook that checks this locally; CI checks every commit in the pull
  request and the pull-request title.
- Releases and `CHANGELOG.md` are produced by release-please from the commit
  history. Do not edit the version or the changelog by hand.

## Submitting a model's results

Follow "Adding a model" in the [README](README.md). A results pull request
contains `results/models.json`, `results/scores/<model>.json`, a label file in
`results/labels/` with its three hidden-control rows, the regenerated
`results/results.json`, and the updated README table. It does not contain output
images. Say in the pull request who or what produced the labels and with what
instruction.

## Changing the scorer or the rubric

A change to any threshold, word list or rule changes published numbers. Such a
pull request regenerates `results/controls.json`, every score file and
`results/results.json`, and states in its description which runs changed verdict.
Every control must still pass.

## How a pull request is judged

Checks green, data files valid against `schema/`, published numbers rebuilt by
the tools rather than typed, and the description says what changed and why.
