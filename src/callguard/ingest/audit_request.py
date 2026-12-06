"""Audit request, transcript hashing, and audit identity contracts."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from callguard.config import DEFAULT_AUDIT_LIMITS, AuditLimits
from callguard.ingest.schema import Transcript
from callguard.ingest.verification import (
    TrustedVerificationEvent,
    validate_production_verification_events,
)


def compute_transcript_hash(transcript: Transcript) -> str:
    """Compute a deterministic SHA-256 hash over the immutable transcript payload."""
    payload: dict[str, Any] = {
        "call_id": transcript.call_id,
        "agent_id": transcript.agent_id,
        "language": transcript.language,
        "turns": [
            {
                "turn_number": turn.turn_number,
                "speaker": turn.speaker,
                "text": turn.text,
                "timestamp": (
                    turn.timestamp.isoformat()
                    if hasattr(turn.timestamp, "isoformat")
                    else turn.timestamp
                ),
            }
            for turn in transcript.turns
        ],
    }
    serialized = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


class AuditIdentity(BaseModel):
    """Canonical composite identity for idempotent audit execution (Decision 1)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    call_id: str = Field(..., min_length=1)
    transcript_hash: str = Field(..., min_length=64, max_length=64)
    policy_catalogue_version: str = Field(..., min_length=1)
    approved_facts_hash: str = Field(..., min_length=64, max_length=64)

    def as_key(self) -> str:
        """Return a deterministic composite string key."""
        return (
            f"{self.call_id}:{self.transcript_hash}:"
            f"{self.policy_catalogue_version}:{self.approved_facts_hash}"
        )


class AuditRequest(BaseModel):
    """Incoming post-call audit request envelope enforcing Phase 1 bounds."""

    model_config = ConfigDict(extra="forbid")

    transcript: Transcript
    verification_events: list[TrustedVerificationEvent] = Field(default_factory=list)
    facts_version: str | None = None
    allow_synthetic_verification: bool = Field(
        default=False,
        description="Must remain False in production; reserved for evaluation adapters.",
    )

    @model_validator(mode="after")
    def validate_limits_and_provenance(self) -> AuditRequest:
        """Enforce provisional turn/character limits and verification provenance."""
        limits: AuditLimits = DEFAULT_AUDIT_LIMITS
        if len(self.transcript.turns) > limits.max_transcript_turns:
            raise ValueError(
                f"Transcript exceeds maximum allowed turns ({limits.max_transcript_turns})."
            )
        for turn in self.transcript.turns:
            if len(turn.text) > limits.max_chars_per_turn:
                raise ValueError(
                    f"Turn {turn.turn_number} exceeds maximum characters ({limits.max_chars_per_turn})."
                )
        if not self.allow_synthetic_verification:
            validate_production_verification_events(self.verification_events)
        return self
