"""Central path, application metadata, and provisional limit configuration for CallGuard."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

PACKAGE_DIR = Path(__file__).resolve().parent
SRC_DIR = PACKAGE_DIR.parent
ROOT_DIR = SRC_DIR.parent

# Runtime policy and demo resources are packaged with the Python distribution.
# Keep the repository copies as the human-edited source of truth; regression
# tests ensure that the packaged copies remain byte-for-byte aligned.
RESOURCES_DIR = PACKAGE_DIR / "resources"
POLICIES_DIR = RESOURCES_DIR / "policies"
DATA_DIR = ROOT_DIR / "data"
SYNTHETIC_DATA_DIR = RESOURCES_DIR / "synthetic"
LABELS_DATA_DIR = DATA_DIR / "labels"
DASHBOARD_STATIC_DIR = PACKAGE_DIR / "dashboard" / "static"

POLICY_CATALOGUE_FILE = POLICIES_DIR / "policy_catalogue.yaml"
APPROVED_FACTS_FILE = POLICIES_DIR / "approved_facts.yaml"
INVARIANTS_FILE = POLICIES_DIR / "invariants.yaml"
DEFAULT_DATABASE_PATH = Path(
    os.environ.get("CALLGUARD_DATABASE_PATH", str(DATA_DIR / "callguard.sqlite3"))
)

APP_NAME = "CallGuard"
APP_VERSION = "0.1.0"
APP_PHASE = "Audit Engine API and SQLite Storage"


class AuditLimits(BaseModel):
    """Provisional engineering limits for CallGuard audit requests and execution.

    These values are initial configuration bounds, not measured capacity guarantees.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    max_request_body_bytes: int = Field(default=256 * 1024, ge=1024)
    max_transcript_turns: int = Field(default=200, ge=1)
    max_chars_per_turn: int = Field(default=10_000, ge=1)
    worker_concurrency: int = Field(default=4, ge=1)
    max_queued_audits: int = Field(default=500, ge=1)
    per_detector_timeout_seconds: float = Field(default=5.0, gt=0.0)
    overall_audit_deadline_seconds: float = Field(default=30.0, gt=0.0)


DEFAULT_AUDIT_LIMITS = AuditLimits()
