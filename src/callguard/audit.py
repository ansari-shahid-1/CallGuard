"""Public in-process entry point for one complete transcript audit."""

from __future__ import annotations

import hashlib
import json
from typing import Iterable

from callguard.decision.engine import combine_detector_results
from callguard.decision.models import AuditDecision
from callguard.detectors.base import PolicyDetector
from callguard.detectors.runner import DetectorRunner
from callguard.ingest.audit_request import AuditRequest, compute_transcript_hash
from callguard.ingest.schema import Transcript
from callguard.ingest.verification import TrustedVerificationEvent
from callguard.normalize.normalizer import normalize_transcript
from callguard.policies.facts_loader import load_approved_facts
from callguard.policies.loader import load_policy_catalogue


def audit_transcript(
    transcript: Transcript,
    verification_events: Iterable[TrustedVerificationEvent] = (),
    *,
    allow_synthetic_verification: bool = False,
    detectors: Iterable[PolicyDetector] | None = None,
    timeout_seconds: float | None = None,
) -> AuditDecision:
    """Run the five required detectors and return an invariant-checked decision.

    ``allow_synthetic_verification`` is intended only for explicitly marked
    evaluation fixtures; production callers must provide trusted service events.
    """
    events = tuple(verification_events)
    request = AuditRequest(
        transcript=transcript,
        verification_events=list(events),
        allow_synthetic_verification=allow_synthetic_verification,
    )
    catalogue = load_policy_catalogue()
    facts = load_approved_facts()
    runner = DetectorRunner(detectors, timeout_seconds) if timeout_seconds is not None else DetectorRunner(detectors)
    results = runner.run(
        normalize_transcript(request.transcript),
        catalogue,
        facts,
        tuple(request.verification_events),
    )
    transcript_hash = compute_transcript_hash(request.transcript)
    identity_payload = {
        "call_id": request.transcript.call_id,
        "transcript_hash": transcript_hash,
        "policy_catalogue_version": catalogue.version,
        "approved_facts_version": facts.version,
        "approved_facts_hash": facts.content_sha256,
    }
    audit_id = "AUD-" + hashlib.sha256(
        json.dumps(identity_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()[:20]
    return combine_detector_results(
        audit_id=audit_id,
        call_id=request.transcript.call_id,
        transcript_hash=transcript_hash,
        policy_catalogue_version=catalogue.version,
        approved_facts_version=facts.version,
        approved_facts_sha256=facts.content_sha256,
        detector_results=results,
        required_policy_ids=tuple(policy.id for policy in catalogue.policies),
    )
