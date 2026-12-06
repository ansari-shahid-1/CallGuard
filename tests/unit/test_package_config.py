"""Packaging metadata must match the Python version used by the lockfiles."""

from __future__ import annotations

import tomllib
from pathlib import Path


def test_project_python_range_matches_locked_runtime() -> None:
    project_file = Path(__file__).parents[2] / "pyproject.toml"
    project = tomllib.loads(project_file.read_text(encoding="utf-8"))

    assert project["project"]["requires-python"] == ">=3.12,<3.13"
