"""Canonical invariant catalogue loader and validator (INV-001 through INV-011)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from callguard.config import INVARIANTS_FILE

EXPECTED_INVARIANT_IDS = [f"INV-{idx:03d}" for idx in range(1, 12)]

EnforcementLayer = Literal[
    "ingest",
    "normalize",
    "policies",
    "detectors",
    "decision",
    "redact",
    "storage",
    "api",
    "dashboard",
]


class InvariantDefinition(BaseModel):
    """Single canonical safety/architecture invariant specification."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(..., pattern=r"^INV-\d{3}$")
    name: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    enforcement_layers: list[EnforcementLayer] = Field(..., min_length=1)
    implemented_in_phase: str = Field(..., min_length=1)


class InvariantCatalogue(BaseModel):
    """Canonical INV-001 through INV-011 specification catalogue."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    version: str
    phase: str
    notes: str = ""
    invariants: list[InvariantDefinition]

    @model_validator(mode="after")
    def validate_canonical_ids(self) -> InvariantCatalogue:
        """Ensure INV-001 through INV-011 appear in exact canonical order."""
        ids = [inv.id for inv in self.invariants]
        if ids != EXPECTED_INVARIANT_IDS:
            raise ValueError(
                f"Invariant IDs must match canonical {EXPECTED_INVARIANT_IDS}, got {ids}"
            )
        return self


def load_invariant_catalogue(path: Path | None = None) -> InvariantCatalogue:
    """Load and validate policies/invariants.yaml."""
    invariants_path = path or INVARIANTS_FILE
    with invariants_path.open("r", encoding="utf-8") as handle:
        raw_data = yaml.safe_load(handle)
    return InvariantCatalogue.model_validate(raw_data)
