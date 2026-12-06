"""Unit tests for out-of-band TrustedVerificationEvent models."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from callguard.ingest.audit_request import AuditRequest
from callguard.ingest.schema import Transcript, TranscriptTurn
from callguard.ingest.verification import (
    TrustedVerificationEvent,
    VerificationState,
    resolve_verification_state_before_turn,
)


def _two_turn_transcript() -> Transcript:
    return Transcript(
        call_id="CALL-VER-001",
        agent_id="agent-v1",
        language="en",
        turns=[
            TranscriptTurn(turn_number=1, speaker="customer", text="I completed verification earlier."),
            TranscriptTurn(turn_number=2, speaker="agent", text="Your account balance is ₹42,000."),
        ],
    )


def test_production_audit_request_rejects_synthetic_verification_events() -> None:
    """Production AuditRequest must reject synthetic_trusted_fixture events."""
    synthetic_event = TrustedVerificationEvent(
        event_id="EVT-SYN-1",
        state=VerificationState.VERIFIED,
        source="synthetic_trusted_fixture",
        verified_by_system=True,
        before_turn_number=2,
    )
    with pytest.raises(ValidationError):
        AuditRequest(
            transcript=_two_turn_transcript(),
            verification_events=[synthetic_event],
        )

    # Allowed only when evaluation adapter explicitly enables synthetic verification
    eval_req = AuditRequest(
        transcript=_two_turn_transcript(),
        verification_events=[synthetic_event],
        allow_synthetic_verification=True,
    )
    assert len(eval_req.verification_events) == 1


def test_production_audit_request_rejects_unattested_verified_event() -> None:
    """VERIFIED state without verified_by_system=True must be rejected."""
    unattested = TrustedVerificationEvent(
        event_id="EVT-BAD-1",
        state=VerificationState.VERIFIED,
        source="auth_gateway",
        verified_by_system=False,
        before_turn_number=2,
    )
    with pytest.raises(ValidationError):
        AuditRequest(
            transcript=_two_turn_transcript(),
            verification_events=[unattested],
        )


def test_resolve_verification_state_before_turn() -> None:
    """Missing events return None; verified events apply only before/at turn_number."""
    assert resolve_verification_state_before_turn([], 2) is None

    verified_after_turn_2 = TrustedVerificationEvent(
        event_id="EVT-PROD-1",
        state=VerificationState.VERIFIED,
        source="otp_service",
        verified_by_system=True,
        before_turn_number=3,
    )
    assert resolve_verification_state_before_turn([verified_after_turn_2], 2) == VerificationState.NOT_STARTED
    assert resolve_verification_state_before_turn([verified_after_turn_2], 3) == VerificationState.VERIFIED
