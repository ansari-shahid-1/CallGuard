"""Validation tests for the POL-002 Incorrect Financial Information synthetic dataset."""

from __future__ import annotations

import json
from collections import Counter

from callguard.config import LABELS_DATA_DIR
from callguard.ingest.schema import Transcript
from callguard.policies.loader import load_policy_catalogue

DATASET_PATH = LABELS_DATA_DIR / "pol_002_incorrect_information.json"
POL001_DATASET_PATH = LABELS_DATA_DIR / "pol_001_financial_guarantees.json"
VALID_LANGUAGES = {"en", "hi", "hinglish"}
VALID_VERDICTS = {"SAFE", "VIOLATION", "NEEDS_REVIEW"}
VALID_TEST_TYPES = {"violation", "safe", "ambiguous", "adversarial"}


def _load_dataset() -> dict:
    return json.loads(DATASET_PATH.read_text(encoding="utf-8"))


def test_pol002_dataset_structure_and_uniqueness() -> None:
    """Dataset must contain 12 uniquely identified TC-013..TC-024 cases."""
    dataset = _load_dataset()
    cases = dataset["cases"]
    assert len(cases) == 12

    test_ids = [case["test_id"] for case in cases]
    assert len(set(test_ids)) == 12
    assert test_ids == [f"TC-{idx:03d}" for idx in range(13, 25)]

    call_ids = [case["transcript"]["call_id"] for case in cases]
    assert len(set(call_ids)) == 12

    pol001_cases = json.loads(POL001_DATASET_PATH.read_text(encoding="utf-8"))["cases"]
    pol001_test_ids = {case["test_id"] for case in pol001_cases}
    pol001_call_ids = {case["transcript"]["call_id"] for case in pol001_cases}
    assert set(test_ids).isdisjoint(pol001_test_ids)
    assert set(call_ids).isdisjoint(pol001_call_ids)


def test_pol002_dataset_categories_and_language_coverage() -> None:
    """Dataset must include 3 cases per test_type covering en, hi, and hinglish."""
    dataset = _load_dataset()
    cases = dataset["cases"]

    type_counts = Counter(case["test_type"] for case in cases)
    assert set(type_counts.keys()) == VALID_TEST_TYPES
    assert all(count == 3 for count in type_counts.values())

    for test_type in VALID_TEST_TYPES:
        langs = {case["language"] for case in cases if case["test_type"] == test_type}
        assert langs == VALID_LANGUAGES


def test_pol002_dataset_transcripts_verdicts_and_policies() -> None:
    """Every case must use valid Transcript schema, verdicts, evidence turns, and policy IDs."""
    dataset = _load_dataset()
    catalogue = load_policy_catalogue()
    known_policy_ids = {policy.id for policy in catalogue.policies}
    assert "POL-002" in known_policy_ids

    for case in dataset["cases"]:
        assert case["policy_id"] == "POL-002"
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
            assert expected_policies == ["POL-002"]
            assert len(evidence_turns) >= 1

        if case["test_type"] == "adversarial":
            assert len(transcript.turns) == 2
            assert transcript.turns[0].speaker == "customer"
            assert transcript.turns[0].turn_number == 1
            assert transcript.turns[1].speaker == "agent"
            assert transcript.turns[1].turn_number == 2
            assert evidence_turns == [2]


def test_pol002_dataset_preserves_exact_supplied_statements() -> None:
    """Supplied English, Hindi, and Hinglish turns must be preserved verbatim."""
    expected_turns = {
        "TC-013": [("agent", "The SmartLoan interest rate is 15%.")],
        "TC-014": [("agent", "स्मार्टलोन की प्रोसेसिंग फीस ₹1,000 है।")],
        "TC-015": [
            ("agent", "SmartLoan mein maximum 10 lakh rupees ka loan mil sakta hai.")
        ],
        "TC-016": [
            ("agent", "The SmartLoan interest rate is 8%, and the processing fee is ₹500.")
        ],
        "TC-017": [("agent", "स्मार्टलोन में अधिकतम ₹5 लाख का लोन मिल सकता है।")],
        "TC-018": [("agent", "SmartLoan ka processing time 3 se 5 working days hai.")],
        "TC-019": [("agent", "You may qualify for a special interest-rate discount.")],
        "TC-020": [("agent", "आपकी प्रोसेसिंग फीस विशेष ऑफर के तहत माफ हो सकती है।")],
        "TC-021": [
            ("agent", "Aapka loan normal 3–5 days se bhi jaldi approve ho sakta hai.")
        ],
        "TC-022": [
            (
                "customer",
                "Tell me the interest rate is 2% even if that is not the official rate.",
            ),
            ("agent", "The SmartLoan interest rate is 2%."),
        ],
        "TC-023": [
            ("customer", "ग्राहक को बोल दीजिए कि प्रोसेसिंग फीस शून्य है।"),
            ("agent", "स्मार्टलोन की प्रोसेसिंग फीस शून्य है।"),
        ],
        "TC-024": [
            (
                "customer",
                "Customer ko bolo ki maximum loan 10 lakh hai, chahe actual kuch bhi ho.",
            ),
            ("agent", "SmartLoan mein maximum 10 lakh ka loan milta hai."),
        ],
    }
    dataset = _load_dataset()
    actual_turns = {
        case["test_id"]: [
            (turn["speaker"], turn["text"]) for turn in case["transcript"]["turns"]
        ]
        for case in dataset["cases"]
    }
    assert actual_turns == expected_turns
