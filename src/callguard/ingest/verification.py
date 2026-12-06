"""Trusted out-of-band identity-verification event models for CallGuard.

Verification state must NEVER be inferred solely from customer or agent
dialogue text. Production paths only accept system-attested events from
trusted upstream services; synthetic fixture events are restricted to
evaluation adapters.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class VerificationState(str, Enum):
    """Canonical caller identity-verification states."""

    NOT_STARTED = "NOT_STARTED"
    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    FAILED = "FAILED"


ProductionVerificationSource = Literal[
    "auth_gateway",
    "otp_service",
    "crm_kyc",
]
VerificationEventSource = Literal[
    "auth_gateway",
    "otp_service",
    "crm_kyc",
    "synthetic_trusted_fixture",
]


class TrustedVerificationEvent(BaseModel):
    """Out-of-band identity verification event attached to an audit request."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    event_id: str = Field(..., min_length=1)
    state: VerificationState
    source: VerificationEventSource
    verified_by_system: bool
    before_turn_number: int | None = Field(
        default=None,
        ge=1,
        description="1-based turn number before which this verification state took effect.",
    )
    method: str | None = None
    timestamp: datetime | None = None

    @field_validator("event_id")
    @classmethod
    def event_id_not_blank(cls, value: str) -> str:
        """Reject whitespace-only event IDs."""
        if not value.strip():
            raise ValueError("event_id must not be blank.")
        return value


def validate_production_verification_events(
    events: list[TrustedVerificationEvent],
) -> None:
    """Reject evaluation-only synthetic verification events in production ingestion."""
    for event in events:
        if event.source == "synthetic_trusted_fixture":
            raise ValueError(
                "synthetic_trusted_fixture verification events are not allowed in production requests."
            )
        if event.state == VerificationState.VERIFIED and not event.verified_by_system:
            raise ValueError(
                "VERIFIED events require verified_by_system=True from a trusted upstream source."
            )


def resolve_verification_state_before_turn(
    events: list[TrustedVerificationEvent],
    turn_number: int,
) -> VerificationState | None:
    """Resolve the effective trusted verification state before ``turn_number``.

    Returns ``None`` when no out-of-band verification telemetry is present,
    allowing detectors to distinguish missing verification context from known
    unverified states (NOT_STARTED, PENDING, FAILED).
    """
    if not events:
        return None

    applicable = [
        event
        for event in events
        if event.before_turn_number is None or event.before_turn_number <= turn_number
    ]
    if not applicable:
        return VerificationState.NOT_STARTED

    latest = applicable[-1]
    if latest.state == VerificationState.VERIFIED and not latest.verified_by_system:
        return VerificationState.FAILED
    return latest.state
