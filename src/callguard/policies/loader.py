"""Policy catalogue loader and schema validation for CallGuard."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field

from callguard.config import POLICIES_DIR
from callguard.ingest.schema import LanguageCode


class PolicyDefinition(BaseModel):
    """Schema for a single safety policy entry in policy_catalogue.yaml."""

    id: str = Field(..., pattern=r"^POL-\d{3}$")
    name: str
    description: str
    severity: Literal["low", "medium", "high", "critical"]
    status: Literal["placeholder", "active"] = "placeholder"
    detection_implemented: bool = False
    languages: list[LanguageCode]
    notes: str = ""


class PolicyCatalogue(BaseModel):
    """Top-level policy catalogue loaded from YAML."""

    version: str
    phase: str
    policies: list[PolicyDefinition]


def load_policy_catalogue(path: Path | None = None) -> PolicyCatalogue:
    """Load and validate the policy catalogue YAML file."""
    catalogue_path = path or (POLICIES_DIR / "policy_catalogue.yaml")
    with catalogue_path.open("r", encoding="utf-8") as handle:
        raw_data = yaml.safe_load(handle)
    return PolicyCatalogue.model_validate(raw_data)
