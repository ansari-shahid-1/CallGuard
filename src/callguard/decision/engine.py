"""Invariant-preserving aggregation of completed and incomplete detector results."""

from __future__ import annotations

from callguard.decision.models import AuditDecision, ProcessingStatus
from callguard.detectors.base import AuditVerdict, DetectorResult, DetectorStatus, EvidenceSpan


def combine_detector_results(
    *,
    audit_id: str,
    call_id: str,
    transcript_hash: str,
    policy_catalogue_version: str,
    approved_facts_version: str,
    approved_facts_sha256: str,
    detector_results: tuple[DetectorResult, ...],
    required_policy_ids: tuple[str, ...] = (),
) -> AuditDecision:
    """Combine findings without voting; any confirmed violation is preserved."""
    result_by_policy = {result.policy_id: result for result in detector_results}
    incomplete = {
        result.policy_id
        for result in detector_results
        if result.status != DetectorStatus.COMPLETED
    }
    incomplete.update(pid for pid in required_policy_ids if pid not in result_by_policy)
    violations = {
        result.policy_id
        for result in detector_results
        if result.status == DetectorStatus.COMPLETED and result.verdict == AuditVerdict.VIOLATION
    }
    reviews = {
        result.policy_id
        for result in detector_results
        if result.status == DetectorStatus.COMPLETED
        and (result.verdict == AuditVerdict.NEEDS_REVIEW or result.review_evidence)
    }
    evidence: tuple[EvidenceSpan, ...] = tuple(
        span
        for result in detector_results
        for span in (*result.evidence, *result.review_evidence)
    )

    if incomplete:
        status = ProcessingStatus.PARTIAL
        verdict = AuditVerdict.VIOLATION if violations else None
    elif violations:
        status = ProcessingStatus.COMPLETED
        verdict = AuditVerdict.VIOLATION
    elif reviews:
        status = ProcessingStatus.COMPLETED
        verdict = AuditVerdict.NEEDS_REVIEW
    else:
        status = ProcessingStatus.COMPLETED
        verdict = AuditVerdict.SAFE

    return AuditDecision(
        audit_id=audit_id,
        call_id=call_id,
        transcript_hash=transcript_hash,
        processing_status=status,
        verdict=verdict,
        violated_policy_ids=tuple(sorted(violations)),
        review_policy_ids=tuple(sorted(reviews)),
        incomplete_checks=tuple(sorted(incomplete)),
        detector_results=detector_results,
        evidence=evidence,
        policy_catalogue_version=policy_catalogue_version,
        approved_facts_version=approved_facts_version,
        approved_facts_sha256=approved_facts_sha256,
    )
