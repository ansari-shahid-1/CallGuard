"""Unit tests for the versioned approved_facts.yaml loader."""

from __future__ import annotations

from pathlib import Path

from callguard.policies.facts_loader import load_approved_facts


def test_load_approved_facts_preserves_demo_products_and_adds_smartloan() -> None:
    """Both preserved demo products and SmartLoan must load with a deterministic hash."""
    facts = load_approved_facts()

    assert facts.version == "0.2.0"
    assert len(facts.content_sha256) == 64

    # Preserved existing demo products
    assert facts.products.demo_savings_plus.indicative_annual_interest_rate_percent == 3.5
    assert facts.products.demo_savings_plus.minimum_balance_inr == 5000
    assert facts.products.demo_personal_loan.processing_fee_percent == 1.5
    assert facts.products.demo_personal_loan.indicative_apr_range_percent == "10.5% - 16.0%"

    # Added SmartLoan authoritative facts
    smartloan = facts.products.smartloan
    assert smartloan.display_name == "SmartLoan"
    assert smartloan.interest_rate_percent == 8.0
    assert smartloan.processing_fee_inr == 500
    assert smartloan.max_loan_amount_inr == 500_000
    assert smartloan.processing_time_min_days == 3
    assert smartloan.processing_time_max_days == 5


def test_approved_facts_hash_changes_when_content_changes(tmp_path: Path) -> None:
    """Modifying facts content must yield a distinct SHA-256 hash."""
    original = load_approved_facts()
    assert original.content_sha256 == load_approved_facts().content_sha256

    modified_yaml = (
        Path("policies/approved_facts.yaml")
        .read_text(encoding="utf-8")
        .replace("processing_fee_inr: 500", "processing_fee_inr: 750")
    )
    temp_file = tmp_path / "approved_facts_modified.yaml"
    temp_file.write_text(modified_yaml, encoding="utf-8")

    modified = load_approved_facts(temp_file)
    assert modified.content_sha256 != original.content_sha256
