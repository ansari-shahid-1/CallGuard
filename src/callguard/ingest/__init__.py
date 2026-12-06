"""Transcript ingestion, audit request, and verification event models."""

from callguard.ingest.audit_request import (
    AuditIdentity,
    AuditRequest,
    compute_transcript_hash,
)
from callguard.ingest.schema import (
    LanguageCode,
    SpeakerRole,
    Transcript,
    TranscriptTurn,
)
from callguard.ingest.verification import (
    TrustedVerificationEvent,
    VerificationEventSource,
    VerificationState,
    resolve_verification_state_before_turn,
    validate_production_verification_events,
)

__all__ = [
    "AuditIdentity",
    "AuditRequest",
    "LanguageCode",
    "SpeakerRole",
    "Transcript",
    "TranscriptTurn",
    "TrustedVerificationEvent",
    "VerificationEventSource",
    "VerificationState",
    "compute_transcript_hash",
    "resolve_verification_state_before_turn",
    "validate_production_verification_events",
]
