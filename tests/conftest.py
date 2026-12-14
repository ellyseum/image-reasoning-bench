from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from irbench import paths
from irbench.score import Tolerance, load_runs


@pytest.fixture(scope="session")
def root() -> Path:
    return paths.root()


@pytest.fixture(scope="session")
def runs() -> list[dict[str, Any]]:
    return load_runs()


@pytest.fixture(scope="session")
def tolerance(root: Path) -> Tolerance:
    tol: Tolerance = json.loads((root / "results" / "controls.json").read_text(encoding="utf-8"))["SCENE_TOL"]
    return tol
