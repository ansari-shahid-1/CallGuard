"""Core typed detector inputs, outcomes, evidence, and policy interface."""

from __future__ import annotations

from enum import Enum
from typing import Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, model_validator

from callguard.config import DEFAULT_AUDIT_LIMITS
from callguard.ingest.schema import SpeakerRole
from callguard.ingest.verification import TrustedVerificationEvent
from callguard.normalize.normalizer import NormalizedTranscript
from callguard.policies.facts_loader import ApprovedFactsCatalogue
from callguard.policies.loader import PolicyDefinition


class AuditVerdict(str, Enum):
    """Canonical safety verdict assigned when determinable."""

    SAFE = "SAFE"
    VIOLATION = "VIOLATION"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class DetectorStatus(str, Enum):
    """Execution outcome of an individual policy detector."""

    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    TIMEOUT = "TIMEOUT"
    SKIPPED = "SKIPPED"


class EvidenceSpan(BaseModel):
    """Grounded evidence citation pointing to a verbatim transcript turn."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    turn_number: int = Field(..., ge=1)
    speaker: SpeakerRole
    verbatim_quote: str = Field(..., min_length=1)
    redacted_quote: str = Field(..., min_length=1)
    policy_id: str = Field(..., pattern=r"^POL-\d{3}$")
    detector_id: str = Field(default="unspecified", min_length=1)
    start_char: int = Field(default=0, ge=0)
    end_char: int = Field(default=0, ge=0)
    reason: str = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_offsets(self) -> EvidenceSpan:
        if self.end_char < self.start_char:
            raise ValueError("end_char must be greater than or equal to start_char")
        return self


class DetectorInput(BaseModel):
    """Immutable input passed to an individual policy detector."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    transcript: NormalizedTranscript
    policy: PolicyDefinition
    approved_facts: ApprovedFactsCatalogue | None = None
    verification_events: tuple[TrustedVerificationEvent, ...] = ()
    timeout_seconds: float = Field(
        default=DEFAULT_AUDIT_LIMITS.per_detector_timeout_seconds,
        gt=0.0,
    )


class DetectorResult(BaseModel):
    """Typed output emitted by a detector execution."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    policy_id: str = Field(..., pattern=r"^POL-\d{3}$")
    detector_id: str = Field(default="unspecified", min_length=1)
    detector_name: str = Field(..., min_length=1)
    detector_version: str = Field(..., min_length=1)
    status: DetectorStatus
    verdict: AuditVerdict | None = None
    evidence: tuple[EvidenceSpan, ...] = ()
    review_evidence: tuple[EvidenceSpan, ...] = ()
    skip_reason: str | None = None
    error_type: str | None = None
    error_message: str | None = None
    duration_ms: float = Field(default=0.0, ge=0.0)

    @model_validator(mode="after")
    def validate_status_consistency(self) -> DetectorResult:
        """Ensure verdict and diagnostic fields match the execution status."""
        if self.status == DetectorStatus.COMPLETED and self.verdict is None:
            raise ValueError("COMPLETED detector result must include a verdict.")
        if self.status != DetectorStatus.COMPLETED and self.verdict is not None:
            raise ValueError(
                f"Detector result with status {self.status.value} must have verdict=None."
            )
        if self.review_evidence and self.verdict not in {
            AuditVerdict.VIOLATION,
            AuditVerdict.NEEDS_REVIEW,
        }:
            raise ValueError("Review evidence requires a VIOLATION or NEEDS_REVIEW verdict.")
        if self.status == DetectorStatus.SKIPPED and not self.skip_reason:
            raise ValueError("SKIPPED detector result must provide skip_reason.")
        if self.status in {DetectorStatus.FAILED, DetectorStatus.TIMEOUT} and not self.error_type:
            raise ValueError(
                f"{self.status.value} detector result must provide error_type."
            )
        return self


@runtime_checkable
class PolicyDetector(Protocol):
    """Interface contract that all Phase 2+ policy detectors will implement."""

    policy_id: str
    detector_id: str
    detector_name: str
    detector_version: str
    depends_on: tuple[str, ...]

    def evaluate(self, detector_input: DetectorInput) -> DetectorResult:
        """Evaluate a normalized transcript against the configured policy."""
        ...
