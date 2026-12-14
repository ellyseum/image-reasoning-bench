"""Every data file validates against its schema and every file it references exists."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from PIL import Image
from referencing import Registry, Resource

from irbench.labels import CONTROL, read_labels


def _registry(root: Path) -> Registry:  # type: ignore[type-arg]
    resources = []
    for p in sorted((root / "schema").glob("*.schema.json")):
        doc = json.loads(p.read_text(encoding="utf-8"))
        resources.append((doc["$id"], Resource.from_contents(doc)))
    return Registry().with_resources(resources)


def _validate(root: Path, schema_name: str, data_path: Path) -> None:
    schema = json.loads((root / "schema" / schema_name).read_text(encoding="utf-8"))
    data = json.loads(data_path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, registry=_registry(root))
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
    assert not errors, f"{data_path.name}: " + "; ".join(f"{list(e.path)}: {e.message}" for e in errors[:5])


def _score_files(root: Path) -> list[Path]:
    return sorted((root / "results" / "scores").glob("*.json"))


@pytest.mark.parametrize("schema_name", sorted(p.name for p in (Path(__file__).parents[1] / "schema").glob("*.json")))
def test_schemas_are_valid(root: Path, schema_name: str) -> None:
    Draft202012Validator.check_schema(json.loads((root / "schema" / schema_name).read_text(encoding="utf-8")))


def test_data_files_validate(root: Path) -> None:
    _validate(root, "runs.schema.json", root / "data" / "runs.json")
    _validate(root, "layouts.schema.json", root / "data" / "layouts.json")
    _validate(root, "models.schema.json", root / "results" / "models.json")
    _validate(root, "controls.schema.json", root / "results" / "controls.json")
    _validate(root, "results.schema.json", root / "results" / "results.json")
    for p in _score_files(root):
        _validate(root, "scores.schema.json", p)


def test_referenced_images_exist(root: Path, runs: list[dict[str, Any]]) -> None:
    for r in runs:
        p = root / r["input"]
        assert p.is_file(), r["input"]
        with Image.open(p) as im:
            assert im.size == (1024, 1024), r["input"]
    for lay in json.loads((root / "data" / "layouts.json").read_text(encoding="utf-8")):
        assert (root / lay["file"]).is_file(), lay["file"]


def test_no_unlisted_inputs(root: Path, runs: list[dict[str, Any]]) -> None:
    listed = {r["input"] for r in runs}
    present = {p.relative_to(root).as_posix() for p in (root / "data" / "inputs").glob("*")}
    assert present == listed


def test_score_files_cover_every_run_and_are_registered(root: Path, runs: list[dict[str, Any]]) -> None:
    models = json.loads((root / "results" / "models.json").read_text(encoding="utf-8"))
    ids = [r["run_id"] for r in runs]
    for p in _score_files(root):
        doc = json.loads(p.read_text(encoding="utf-8"))
        assert doc["model"] == p.stem
        assert doc["model"] in models
        assert [x["run_id"] for x in doc["results"]] == ids


def test_label_files_reference_known_runs_and_models(root: Path, runs: list[dict[str, Any]]) -> None:
    models = set(json.loads((root / "results" / "models.json").read_text(encoding="utf-8")))
    ids = {r["run_id"] for r in runs}
    for p in sorted((root / "results" / "labels").glob("*.csv")):
        labels = read_labels(p)
        seen: set[tuple[str, str]] = set()
        for lb in labels:
            assert lb.model in models or lb.model == CONTROL, (p.name, lb)
            assert lb.run_id in ids, (p.name, lb)
            assert (lb.model, lb.run_id) not in seen, (p.name, lb)
            seen.add((lb.model, lb.run_id))
        assert any(lb.model == CONTROL for lb in labels), f"{p.name} has no hidden-control rows"
