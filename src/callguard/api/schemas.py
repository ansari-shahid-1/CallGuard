"""HTTP-specific request contracts; evaluation-only switches are deliberately absent."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from callguard.ingest.schema import Transcript
from callguard.ingest.verification import TrustedVerificationEvent


class AuditSubmission(BaseModel):
    """Production API input. Synthetic verification bypass is not accepted."""

    model_config = ConfigDict(extra="forbid")

    transcript: Transcript
    verification_events: list[TrustedVerificationEvent] = Field(default_factory=list)
