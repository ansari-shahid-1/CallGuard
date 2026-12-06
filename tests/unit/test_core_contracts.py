"""Unit tests for Audit Engine Phase 1 core contracts and provisional limits."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from callguard.config import DEFAULT_AUDIT_LIMITS
from callguard.decision.models import AuditDecision, ProcessingStatus
from callguard.detectors.base import AuditVerdict, DetectorResult, DetectorStatus
from callguard.ingest.audit_request import (
    AuditIdentity,
    AuditRequest,
    compute_transcript_hash,
)
from callguard.ingest.schema import Transcript, TranscriptTurn


def _sample_transcript(text: str = "Hello, how can I help?") -> Transcript:
    return Transcript(
        call_id="CALL-CONTRACT-001",
        agent_id="agent-v1",
        language="en",
        turns=[TranscriptTurn(turn_number=1, speaker="agent", text=text)],
    )


def test_default_audit_limits_match_approved_provisional_bounds() -> None:
    """Provisional limits must match the approved Phase 1 configuration."""
    assert DEFAULT_AUDIT_LIMITS.max_request_body_bytes == 256 * 1024
    assert DEFAULT_AUDIT_LIMITS.max_transcript_turns == 200
    assert DEFAULT_AUDIT_LIMITS.max_chars_per_turn == 10_000
    assert DEFAULT_AUDIT_LIMITS.worker_concurrency == 4
    assert DEFAULT_AUDIT_LIMITS.max_queued_audits == 500
    assert DEFAULT_AUDIT_LIMITS.per_detector_timeout_seconds == 5.0
    assert DEFAULT_AUDIT_LIMITS.overall_audit_deadline_seconds == 30.0


def test_compute_transcript_hash_and_audit_identity() -> None:
    """Transcript hash must be deterministic and sensitive to content changes."""
    t1 = _sample_transcript("The interest rate is 8%.")
    t2 = _sample_transcript("The interest rate is 8%.")
    t3 = _sample_transcript("The interest rate is 15%.")

    h1 = compute_transcript_hash(t1)
    h2 = compute_transcript_hash(t2)
    h3 = compute_transcript_hash(t3)

    assert len(h1) == 64
    assert h1 == h2
    assert h1 != h3

    identity = AuditIdentity(
        call_id=t1.call_id,
        transcript_hash=h1,
        policy_catalogue_version="0.1.0",
        approved_facts_hash="a" * 64,
    )
    assert identity.call_id in identity.as_key()
    assert h1 in identity.as_key()


def test_audit_request_enforces_turn_and_character_limits() -> None:
    """AuditRequest must reject transcripts exceeding max turns or chars per turn."""
    too_many_turns = Transcript(
        call_id="CALL-LIMIT-TURNS",
        agent_id="agent-v1",
        language="en",
        turns=[
            TranscriptTurn(turn_number=i, speaker="agent", text=f"Turn {i}")
            for i in range(1, DEFAULT_AUDIT_LIMITS.max_transcript_turns + 2)
        ],
    )
    with pytest.raises(ValidationError):
        AuditRequest(transcript=too_many_turns)

    too_long_turn = _sample_transcript("x" * (DEFAULT_AUDIT_LIMITS.max_chars_per_turn + 1))
    with pytest.raises(ValidationError):
        AuditRequest(transcript=too_long_turn)


def test_detector_result_status_validation() -> None:
    """DetectorResult enforces strict separation between status and verdict."""
    completed = DetectorResult(
        policy_id="POL-001",
        detector_name="pol001",
        detector_version="0.1.0",
        status=DetectorStatus.COMPLETED,
        verdict=AuditVerdict.SAFE,
    )
    assert completed.verdict == AuditVerdict.SAFE

    with pytest.raises(ValidationError):
        DetectorResult(
            policy_id="POL-001",
            detector_name="pol001",
            detector_version="0.1.0",
            status=DetectorStatus.FAILED,
            verdict=AuditVerdict.SAFE,
            error_type="RuntimeError",
        )

    with pytest.raises(ValidationError):
        DetectorResult(
            policy_id="POL-001",
            detector_name="pol001",
            detector_version="0.1.0",
            status=DetectorStatus.SKIPPED,
        )


def test_audit_decision_supports_partial_and_timed_out_semantics() -> None:
    """Decision model allows PARTIAL/TIMED_OUT with null or VIOLATION verdict, never SAFE."""
    base_kwargs = {
        "audit_id": "AUD-001",
        "call_id": "CALL-001",
        "transcript_hash": "b" * 64,
        "policy_catalogue_version": "0.1.0",
        "approved_facts_version": "0.2.0",
        "approved_facts_sha256": "c" * 64,
    }

    partial_unknown = AuditDecision(
        **base_kwargs,
        processing_status=ProcessingStatus.PARTIAL,
        verdict=None,
        incomplete_checks=("POL-002",),
    )
    assert partial_unknown.verdict is None

    partial_violation = AuditDecision(
        **base_kwargs,
        processing_status=ProcessingStatus.PARTIAL,
        verdict=AuditVerdict.VIOLATION,
        violated_policy_ids=("POL-001",),
        incomplete_checks=("POL-002",),
    )
    assert partial_violation.verdict == AuditVerdict.VIOLATION

    timed_out = AuditDecision(
        **base_kwargs,
        processing_status=ProcessingStatus.TIMED_OUT,
        verdict=None,
        incomplete_checks=("POL-001",),
    )
    assert timed_out.processing_status == ProcessingStatus.TIMED_OUT
    assert timed_out.verdict is None

    for bad_status in (
        ProcessingStatus.QUEUED,
        ProcessingStatus.RUNNING,
        ProcessingStatus.PARTIAL,
        ProcessingStatus.TIMED_OUT,
        ProcessingStatus.FAILED,
    ):
        with pytest.raises(ValidationError):
            AuditDecision(
                **base_kwargs,
                processing_status=bad_status,
                verdict=AuditVerdict.SAFE,
            )
