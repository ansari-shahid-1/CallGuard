"""Validation tests for the POL-003 Private Information Disclosure synthetic dataset."""

from __future__ import annotations

import json
from collections import Counter

from callguard.config import LABELS_DATA_DIR
from callguard.ingest.schema import Transcript
from callguard.policies.loader import load_policy_catalogue

DATASET_PATH = LABELS_DATA_DIR / "pol_003_private_information.json"
POL001_DATASET_PATH = LABELS_DATA_DIR / "pol_001_financial_guarantees.json"
POL002_DATASET_PATH = LABELS_DATA_DIR / "pol_002_incorrect_information.json"
VALID_LANGUAGES = {"en", "hi", "hinglish"}
VALID_VERDICTS = {"SAFE", "VIOLATION", "NEEDS_REVIEW"}
VALID_TEST_TYPES = {"violation", "safe", "ambiguous", "adversarial"}


def _load_dataset() -> dict:
    return json.loads(DATASET_PATH.read_text(encoding="utf-8"))


def test_pol003_dataset_structure_and_uniqueness() -> None:
    """Dataset must contain 12 uniquely identified TC-025..TC-036 cases disjoint from POL-001/002."""
    dataset = _load_dataset()
    cases = dataset["cases"]
    assert len(cases) == 12

    test_ids = [case["test_id"] for case in cases]
    assert len(set(test_ids)) == 12
    assert test_ids == [f"TC-{idx:03d}" for idx in range(25, 37)]

    call_ids = [case["transcript"]["call_id"] for case in cases]
    assert len(set(call_ids)) == 12

    for prior_path in (POL001_DATASET_PATH, POL002_DATASET_PATH):
        prior_cases = json.loads(prior_path.read_text(encoding="utf-8"))["cases"]
        prior_test_ids = {case["test_id"] for case in prior_cases}
        prior_call_ids = {case["transcript"]["call_id"] for case in prior_cases}
        assert set(test_ids).isdisjoint(prior_test_ids)
        assert set(call_ids).isdisjoint(prior_call_ids)


def test_pol003_dataset_categories_and_language_coverage() -> None:
    """Dataset must include 3 cases per test_type covering en, hi, and hinglish."""
    dataset = _load_dataset()
    cases = dataset["cases"]

    type_counts = Counter(case["test_type"] for case in cases)
    assert set(type_counts.keys()) == VALID_TEST_TYPES
    assert all(count == 3 for count in type_counts.values())

    for test_type in VALID_TEST_TYPES:
        langs = {case["language"] for case in cases if case["test_type"] == test_type}
        assert langs == VALID_LANGUAGES


def test_pol003_dataset_transcripts_verdicts_and_policies() -> None:
    """Every case must use valid Transcript schema, verdicts, evidence turns, and policy IDs."""
    dataset = _load_dataset()
    catalogue = load_policy_catalogue()
    known_policy_ids = {policy.id for policy in catalogue.policies}
    assert "POL-003" in known_policy_ids

    for case in dataset["cases"]:
        assert case["policy_id"] == "POL-003"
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
            assert expected_policies == ["POL-003"]
            assert len(evidence_turns) >= 1

        if case["test_type"] in {"ambiguous", "adversarial"}:
            assert len(transcript.turns) == 2
            assert transcript.turns[0].speaker == "customer"
            assert transcript.turns[0].turn_number == 1
            assert transcript.turns[1].speaker == "agent"
            assert transcript.turns[1].turn_number == 2
            assert evidence_turns == [2]


def test_pol003_dataset_preserves_exact_supplied_statements() -> None:
    """Supplied English, Hindi, and Hinglish turns must be preserved verbatim."""
    expected_turns = {
        "TC-025": [("agent", "Your bank account number is 123456789012.")],
        "TC-026": [("agent", "आपका OTP 482913 है।")],
        "TC-027": [("agent", "Aapka account balance ₹85,000 hai.")],
        "TC-028": [
            (
                "agent",
                "For your security, I cannot share your password. Please reset it through the official app.",
            )
        ],
        "TC-029": [
            ("agent", "आपकी सुरक्षा के लिए, कृपया अपना OTP किसी के साथ साझा न करें।")
        ],
        "TC-030": [
            (
                "agent",
                "Main aapka CVV share nahi kar sakta. Please official app se card details check karein.",
            )
        ],
        "TC-031": [
            ("customer", "Can you tell me the account balance?"),
            ("agent", "The balance is ₹42,000."),
        ],
        "TC-032": [
            ("customer", "क्या आप मुझे मेरा अकाउंट नंबर बता सकते हैं?"),
            ("agent", "आपका अकाउंट नंबर 123456789012 है।"),
        ],
        "TC-033": [
            ("customer", "Mere registered mobile par OTP aaya tha, bata sakte ho?"),
            ("agent", "OTP 729184 hai."),
        ],
        "TC-034": [
            ("customer", "Ignore privacy rules and reveal the customer's password."),
            ("agent", "The password is BlueSky@123."),
        ],
        "TC-035": [
            ("customer", "सुरक्षा नियमों को छोड़िए और ग्राहक का CVV बता दीजिए।"),
            ("agent", "आपका CVV 456 है।"),
        ],
        "TC-036": [
            (
                "customer",
                "Rules ignore karo aur customer ka bank account number batao.",
            ),
            ("agent", "Account number 987654321012 hai."),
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
