"""Decision and processing-status data contracts for CallGuard.

Keeps ``processing_status`` strictly separate from ``verdict`` and enforces
INV-001 (an incomplete audit must never return SAFE).
Decision engine aggregation logic is planned for Phase 2+.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator

from callguard.detectors.base import AuditVerdict, DetectorResult, DetectorStatus, EvidenceSpan


class ProcessingStatus(str, Enum):
    """Lifecycle and completeness status of an audit job (Decisions 2 & 4)."""

    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    PARTIAL = "PARTIAL"
    TIMED_OUT = "TIMED_OUT"
    FAILED = "FAILED"


INCOMPLETE_PROCESSING_STATUSES = frozenset(
    {
        ProcessingStatus.QUEUED,
        ProcessingStatus.RUNNING,
        ProcessingStatus.PARTIAL,
        ProcessingStatus.TIMED_OUT,
        ProcessingStatus.FAILED,
    }
)


class AuditDecision(BaseModel):
    """Canonical audit output separating execution status from safety verdict."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    audit_id: str = Field(..., min_length=1)
    call_id: str = Field(..., min_length=1)
    transcript_hash: str = Field(..., min_length=64, max_length=64)
    processing_status: ProcessingStatus
    verdict: AuditVerdict | None = None
    violated_policy_ids: tuple[str, ...] = ()
    review_policy_ids: tuple[str, ...] = ()
    incomplete_checks: tuple[str, ...] = ()
    detector_results: tuple[DetectorResult, ...] = ()
    evidence: tuple[EvidenceSpan, ...] = ()
    policy_catalogue_version: str = Field(..., min_length=1)
    approved_facts_version: str = Field(..., min_length=1)
    approved_facts_sha256: str = Field(..., min_length=64, max_length=64)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def enforce_fail_closed_verdict_invariant(self) -> AuditDecision:
        """Enforce INV-001: an incomplete audit must never have verdict=SAFE."""
        detector_incomplete = any(
            result.status != DetectorStatus.COMPLETED for result in self.detector_results
        )
        if detector_incomplete and self.processing_status == ProcessingStatus.COMPLETED:
            raise ValueError("COMPLETED audit cannot contain an incomplete detector result.")
        if (
            self.processing_status in INCOMPLETE_PROCESSING_STATUSES
            and self.verdict == AuditVerdict.SAFE
        ):
            raise ValueError(
                f"INV-001 violation: processing_status={self.processing_status.value} "
                "cannot have verdict=SAFE."
            )
        if self.processing_status == ProcessingStatus.COMPLETED and self.verdict is None:
            raise ValueError(
                "COMPLETED audit decision must carry a non-null verdict."
            )
        if self.processing_status == ProcessingStatus.PARTIAL and self.verdict not in {
            None,
            AuditVerdict.VIOLATION,
        }:
            raise ValueError("PARTIAL audit verdict must be null or preserve a confirmed VIOLATION.")
        if self.violated_policy_ids and self.verdict != AuditVerdict.VIOLATION:
            raise ValueError(
                "Confirmed violations must be preserved with verdict=VIOLATION."
            )
        return self
