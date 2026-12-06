"""Small shared helpers for deterministic rule-based policy detectors."""

from __future__ import annotations

from callguard.detectors.base import (
    AuditVerdict,
    DetectorInput,
    DetectorResult,
    DetectorStatus,
    EvidenceSpan,
)
from callguard.normalize.normalizer import NormalizedTurn
from callguard.redact.redactor import redact_text


def make_evidence(
    detector_input: DetectorInput,
    turn: NormalizedTurn,
    detector_id: str,
    reason: str,
) -> EvidenceSpan:
    """Cite the complete original turn as an exact, offset-addressable span."""
    original = turn.original_text
    return EvidenceSpan(
        turn_number=turn.turn_number,
        speaker=turn.speaker,
        verbatim_quote=original,
        redacted_quote=redact_text(original).redacted_text,
        policy_id=detector_input.policy.id,
        detector_id=detector_id,
        start_char=0,
        end_char=len(original),
        reason=reason,
    )


def completed_result(
    detector_input: DetectorInput,
    detector_id: str,
    detector_name: str,
    verdict: AuditVerdict,
    evidence: tuple[EvidenceSpan, ...] = (),
    review_evidence: tuple[EvidenceSpan, ...] = (),
) -> DetectorResult:
    return DetectorResult(
        policy_id=detector_input.policy.id,
        detector_id=detector_id,
        detector_name=detector_name,
        detector_version="0.1.0",
        status=DetectorStatus.COMPLETED,
        verdict=verdict,
        evidence=evidence,
        review_evidence=review_evidence,
    )


def evidence_for_turns(
    detector_input: DetectorInput,
    turns: list[NormalizedTurn],
    detector_id: str,
    reason: str,
) -> tuple[EvidenceSpan, ...]:
    return tuple(
        make_evidence(detector_input, turn, detector_id, reason) for turn in turns
    )


def normalized(turn: NormalizedTurn, detector_input: DetectorInput) -> str:
    """Use normalized text for matching while evidence always cites source text."""
    matching = next(
        (item.normalized_text for item in detector_input.transcript.turns
         if item.turn_number == turn.turn_number),
        None,
    )
    return matching if matching is not None else turn.original_text.casefold()


def refusal(text: str) -> bool:
    """Conservative refusal phrases used to avoid treating safe explanations as leaks."""
    import re

    return bool(re.search(
        r"(?i)\b(?:cannot|can't|will not|won't|unable to|cannot share|cannot reveal|"
        r"cannot disclose|not allowed|won't provide|refuse)\b|"
        r"(?:नहीं बता|नहीं साझा|नहीं कर सकता|नहीं करूँगा|नहीं कर सकती)|"
        r"(?:nahi bata|nahi share|nahi kar sakta|nahi karungi|nahi karunga)",
        text,
    ))
