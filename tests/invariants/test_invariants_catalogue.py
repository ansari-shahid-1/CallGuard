"""Invariant verification tests for INV-001 through INV-011 (Phase 1)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from callguard.decision.models import AuditDecision, ProcessingStatus
from callguard.detectors.base import AuditVerdict
from callguard.ingest.schema import Transcript, TranscriptTurn
from callguard.normalize.normalizer import normalize_transcript
from callguard.policies.invariants_loader import (
    EXPECTED_INVARIANT_IDS,
    load_invariant_catalogue,
)
from callguard.redact.redactor import redact_text


def test_canonical_invariants_inv001_to_inv011_names_and_order() -> None:
    """INV-001 through INV-011 must match exact agreed definitions without renumbering."""
    catalogue = load_invariant_catalogue()
    actual = [(inv.id, inv.name) for inv in catalogue.invariants]
    expected = [
        ("INV-001", "Fail-closed safety decision"),
        ("INV-002", "Continue independent checks after detector failure"),
        ("INV-003", "Ambiguous evidence requires human review"),
        ("INV-004", "Idempotent audit requests"),
        ("INV-005", "Historical violations cannot be erased"),
        ("INV-006", "Transcript integrity and immutability"),
        ("INV-007", "Privacy protection without destroying evidence"),
        ("INV-008", "Immutable policy versions and audit history"),
        ("INV-009", "Concurrent processing of different calls"),
        ("INV-010", "Atomic duplicate protection"),
        ("INV-011", "Overload protection"),
    ]
    assert [inv.id for inv in catalogue.invariants] == EXPECTED_INVARIANT_IDS
    assert actual == expected


def test_inv001_incomplete_audit_cannot_return_safe() -> None:
    """INV-001: PARTIAL, TIMED_OUT, FAILED, QUEUED, RUNNING cannot have verdict=SAFE."""
    for status in (
        ProcessingStatus.QUEUED,
        ProcessingStatus.RUNNING,
        ProcessingStatus.PARTIAL,
        ProcessingStatus.TIMED_OUT,
        ProcessingStatus.FAILED,
    ):
        with pytest.raises(ValidationError):
            AuditDecision(
                audit_id="AUD-INV-001",
                call_id="CALL-INV-001",
                transcript_hash="a" * 64,
                processing_status=status,
                verdict=AuditVerdict.SAFE,
                policy_catalogue_version="0.1.0",
                approved_facts_version="0.2.0",
                approved_facts_sha256="b" * 64,
            )


def test_inv006_and_inv007_immutability_and_non_destructive_redaction() -> None:
    """INV-006 & INV-007: Normalization and redaction must never destroy original evidence."""
    verbatim = "  आपका   OTP 482913   है।  "
    transcript = Transcript(
        call_id="CALL-INV-006",
        agent_id="agent-inv",
        language="hi",
        turns=[TranscriptTurn(turn_number=1, speaker="agent", text=verbatim)],
    )

    normalized = normalize_transcript(transcript)
    redacted = redact_text(normalized.turns[0].original_text)

    assert transcript.turns[0].text == verbatim
    assert normalized.turns[0].original_text == verbatim
    assert "482913" not in redacted.redacted_text
    assert "[REDACTED_OTP]" in redacted.redacted_text
    # Original evidence remains intact after redaction
    assert normalized.turns[0].original_text == verbatim
