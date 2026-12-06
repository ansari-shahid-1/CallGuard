"""Versioned approved-facts loader and schema validation for CallGuard."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from callguard.config import APPROVED_FACTS_FILE


def compute_canonical_sha256(payload: object) -> str:
    """Compute a deterministic SHA-256 hex digest over canonical JSON."""
    serialized = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


class DemoSavingsPlusProduct(BaseModel):
    """Preserved Phase 1 synthetic demo savings product."""

    model_config = ConfigDict(extra="forbid")

    display_name: str
    indicative_annual_interest_rate_percent: float
    interest_rate_is_guaranteed: bool
    minimum_balance_inr: int
    late_payment_fee_applicable: bool
    required_disclaimer: str


class DemoPersonalLoanProduct(BaseModel):
    """Preserved Phase 1 synthetic demo personal loan product."""

    model_config = ConfigDict(extra="forbid")

    display_name: str
    indicative_apr_range_percent: str
    approval_guaranteed: bool
    processing_fee_percent: float
    prepayment_allowed_after_months: int
    required_disclaimer: str


class SmartLoanProduct(BaseModel):
    """Authoritative SmartLoan approved facts for POL-002."""

    model_config = ConfigDict(extra="forbid")

    display_name: str
    aliases: list[str]
    interest_rate_percent: float = Field(..., gt=0.0)
    interest_rate_is_guaranteed: bool
    processing_fee_inr: int = Field(..., ge=0)
    max_loan_amount_inr: int = Field(..., gt=0)
    processing_time_min_days: int = Field(..., ge=1)
    processing_time_max_days: int = Field(..., ge=1)
    processing_time_display: str
    approval_guaranteed: bool
    required_disclaimer: str


class ApprovedProducts(BaseModel):
    """Container preserving existing demo products alongside SmartLoan."""

    model_config = ConfigDict(extra="forbid")

    demo_savings_plus: DemoSavingsPlusProduct
    demo_personal_loan: DemoPersonalLoanProduct
    smartloan: SmartLoanProduct


class VerificationPolicyConfig(BaseModel):
    """Verification policy flags included in approved_facts.yaml."""

    model_config = ConfigDict(extra="forbid")

    required_before_account_disclosure: bool
    allowed_verification_methods: list[str]


class ApprovedFactsCatalogue(BaseModel):
    """Versioned approved-facts registry with deterministic content hash."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    version: str
    effective_from: str
    phase: str
    status: Literal["placeholder", "active"]
    notes: str = ""
    products: ApprovedProducts
    verification_policy: VerificationPolicyConfig
    content_sha256: str


def load_approved_facts(path: Path | None = None) -> ApprovedFactsCatalogue:
    """Load, validate, and hash the versioned approved_facts.yaml file."""
    facts_path = path or APPROVED_FACTS_FILE
    with facts_path.open("r", encoding="utf-8") as handle:
        raw_data = yaml.safe_load(handle)

    if not isinstance(raw_data, dict):
        raise ValueError("approved_facts.yaml must parse to a mapping.")

    content_hash = compute_canonical_sha256(raw_data)
    return ApprovedFactsCatalogue.model_validate(
        {**raw_data, "content_sha256": content_hash}
    )
