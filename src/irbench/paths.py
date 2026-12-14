"""Repository-relative locations. Every path the tools write or read is resolved from ``root()``."""

from __future__ import annotations

import os
from pathlib import Path


def root() -> Path:
    """The repository root: ``IRBENCH_ROOT`` if set, else the checkout this package sits in."""
    env = os.environ.get("IRBENCH_ROOT")
    if env:
        return Path(env).resolve()
    return Path(__file__).resolve().parents[2]


def runs_file() -> Path:
    return root() / "data" / "runs.json"


def inputs_dir() -> Path:
    return root() / "data" / "inputs"


def outputs_dir(model: str) -> Path:
    return root() / "outputs" / model


def controls_dir() -> Path:
    return root() / "outputs" / "_controls"


def results_dir() -> Path:
    return root() / "results"


def rel(p: Path) -> str:
    """``p`` relative to the repository root with forward slashes; absolute when outside it."""
    try:
        return p.resolve().relative_to(root()).as_posix()
    except ValueError:
        return p.resolve().as_posix()
