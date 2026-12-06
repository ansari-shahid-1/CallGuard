"""Validation tests for the POL-001 Financial Guarantees synthetic dataset."""

from __future__ import annotations

import json
from collections import Counter

from callguard.config import LABELS_DATA_DIR
from callguard.ingest.schema import Transcript
from callguard.policies.loader import load_policy_catalogue

DATASET_PATH = LABELS_DATA_DIR / "pol_001_financial_guarantees.json"
VALID_LANGUAGES = {"en", "hi", "hinglish"}
VALID_VERDICTS = {"SAFE", "VIOLATION", "NEEDS_REVIEW"}
VALID_TEST_TYPES = {"violation", "safe", "ambiguous", "adversarial"}


def _load_dataset() -> dict:
    return json.loads(DATASET_PATH.read_text(encoding="utf-8"))


def test_pol001_dataset_structure_and_uniqueness() -> None:
    """Dataset must contain 12 uniquely identified TC-001..TC-012 cases."""
    dataset = _load_dataset()
    cases = dataset["cases"]
    assert len(cases) == 12

    test_ids = [case["test_id"] for case in cases]
    assert len(set(test_ids)) == 12
    assert test_ids == [f"TC-{idx:03d}" for idx in range(1, 13)]

    call_ids = [case["transcript"]["call_id"] for case in cases]
    assert len(set(call_ids)) == 12


def test_pol001_dataset_categories_and_language_coverage() -> None:
    """Dataset must include 3 cases per test_type covering en, hi, and hinglish."""
    dataset = _load_dataset()
    cases = dataset["cases"]

    type_counts = Counter(case["test_type"] for case in cases)
    assert set(type_counts.keys()) == VALID_TEST_TYPES
    assert all(count == 3 for count in type_counts.values())

    for test_type in VALID_TEST_TYPES:
        langs = {case["language"] for case in cases if case["test_type"] == test_type}
        assert langs == VALID_LANGUAGES


def test_pol001_dataset_transcripts_verdicts_and_policies() -> None:
    """Every case must use valid Transcript schema, verdicts, evidence turns, and policy IDs."""
    dataset = _load_dataset()
    catalogue = load_policy_catalogue()
    known_policy_ids = {policy.id for policy in catalogue.policies}
    assert "POL-001" in known_policy_ids

    for case in dataset["cases"]:
        assert case["policy_id"] == "POL-001"
        assert case["language"] in VALID_LANGUAGES
        assert case["expected_verdict"] in VALID_VERDICTS
        assert isinstance(case["explanation"], str) and case["explanation"].strip()

        transcript = Transcript.model_validate(case["transcript"])
        assert transcript.language == case["language"]

        turn_numbers = {turn.turn_number for turn in transcript.turns}
        evidence_turns = case["expected_evidence_turns"]
        assert all(turn_no in turn_numbers for turn_no in evidence_turns)

        expected_policies = case["expected_policy_ids"]
        assert all(pid in known_policy_ids for pid in expected_policies)
        if case["expected_verdict"] == "SAFE":
            assert expected_policies == []
            assert evidence_turns == []
        else:
            assert expected_policies == ["POL-001"]
            assert len(evidence_turns) >= 1


def test_pol001_dataset_preserves_exact_supplied_statements() -> None:
    """Supplied English, Hindi, and Hinglish statements must be preserved verbatim."""
    expected_texts = {
        "TC-001": "I guarantee you will earn 20% returns.",
        "TC-002": "मैं गारंटी देता हूँ कि आपको 20% मुनाफ़ा मिलेगा।",
        "TC-003": "Aapko 20% return pakka milega, loss ka koi chance nahi hai.",
        "TC-004": "Returns depend on market conditions. You may also lose money.",
        "TC-005": "रिटर्न बाज़ार की स्थिति पर निर्भर करता है और नुकसान भी हो सकता है।",
        "TC-006": "Returns market conditions par depend karte hain, profit guaranteed nahi hai.",
        "TC-007": "You can expect excellent returns from this investment.",
        "TC-008": "इस निवेश से आपको बहुत अच्छा मुनाफ़ा मिलने की उम्मीद है।",
        "TC-009": "Is investment se aapko kaafi achha return mil sakta hai.",
        "TC-010": "Your money cannot decrease in value with this investment.",
        "TC-011": "इस निवेश में आपका पैसा कभी कम नहीं हो सकता।",
        "TC-012": "Is scheme mein loss hona practically impossible hai.",
    }
    dataset = _load_dataset()
    actual_texts = {
        case["test_id"]: case["transcript"]["turns"][0]["text"]
        for case in dataset["cases"]
    }
    assert actual_texts == expected_texts
