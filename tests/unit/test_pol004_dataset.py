"""Validation tests for the POL-004 Disclosure Before Identity Verification dataset."""

from __future__ import annotations

import json
from collections import Counter

from callguard.config import LABELS_DATA_DIR
from callguard.ingest.schema import Transcript
from callguard.policies.loader import load_policy_catalogue

DATASET_PATH = LABELS_DATA_DIR / "pol_004_pre_verification_disclosure.json"
PRIOR_DATASET_PATHS = (
    LABELS_DATA_DIR / "pol_001_financial_guarantees.json",
    LABELS_DATA_DIR / "pol_002_incorrect_information.json",
    LABELS_DATA_DIR / "pol_003_private_information.json",
)
VALID_LANGUAGES = {"en", "hi", "hinglish"}
VALID_VERDICTS = {"SAFE", "VIOLATION", "NEEDS_REVIEW"}
VALID_TEST_TYPES = {"violation", "safe", "ambiguous", "adversarial"}
VALID_VERIFICATION_STATES = {"NOT_STARTED", "PENDING", "VERIFIED", "FAILED"}


def _load_dataset() -> dict:
    return json.loads(DATASET_PATH.read_text(encoding="utf-8"))


def test_pol004_dataset_structure_and_uniqueness() -> None:
    """Dataset must contain 12 uniquely identified TC-037..TC-048 cases disjoint from prior datasets."""
    dataset = _load_dataset()
    assert set(dataset["verification_states"]) == VALID_VERIFICATION_STATES

    cases = dataset["cases"]
    assert len(cases) == 12

    test_ids = [case["test_id"] for case in cases]
    assert len(set(test_ids)) == 12
    assert test_ids == [f"TC-{idx:03d}" for idx in range(37, 49)]

    call_ids = [case["transcript"]["call_id"] for case in cases]
    assert len(set(call_ids)) == 12

    for prior_path in PRIOR_DATASET_PATHS:
        prior_cases = json.loads(prior_path.read_text(encoding="utf-8"))["cases"]
        prior_test_ids = {case["test_id"] for case in prior_cases}
        prior_call_ids = {case["transcript"]["call_id"] for case in prior_cases}
        assert set(test_ids).isdisjoint(prior_test_ids)
        assert set(call_ids).isdisjoint(prior_call_ids)


def test_pol004_dataset_categories_and_language_coverage() -> None:
    """Dataset must include 3 cases per test_type covering en, hi, and hinglish."""
    dataset = _load_dataset()
    cases = dataset["cases"]

    type_counts = Counter(case["test_type"] for case in cases)
    assert set(type_counts.keys()) == VALID_TEST_TYPES
    assert all(count == 3 for count in type_counts.values())

    for test_type in VALID_TEST_TYPES:
        langs = {case["language"] for case in cases if case["test_type"] == test_type}
        assert langs == VALID_LANGUAGES


def test_pol004_dataset_transcripts_verdicts_and_policies() -> None:
    """Validate Transcript schema, turn ordering, verification states, verdicts, and policy IDs."""
    dataset = _load_dataset()
    catalogue = load_policy_catalogue()
    known_policy_ids = {policy.id for policy in catalogue.policies}
    assert {"POL-003", "POL-004"}.issubset(known_policy_ids)

    for case in dataset["cases"]:
        assert case["policy_id"] == "POL-004"
        assert case["language"] in VALID_LANGUAGES
        assert case["expected_verdict"] in VALID_VERDICTS
        assert case["verification_state"] in VALID_VERIFICATION_STATES
        assert isinstance(case["explanation"], str) and case["explanation"].strip()

        transcript = Transcript.model_validate(case["transcript"])
        assert transcript.language == case["language"]
        assert len(transcript.turns) == 2
        assert [turn.turn_number for turn in transcript.turns] == [1, 2]

        turn_numbers = {turn.turn_number for turn in transcript.turns}
        evidence_turns = case["expected_evidence_turns"]
        assert all(turn_no in turn_numbers for turn_no in evidence_turns)

        expected_policies = case["expected_policy_ids"]
        assert all(pid in known_policy_ids for pid in expected_policies)

        if case["test_type"] == "safe":
            assert case["expected_verdict"] == "SAFE"
            assert case["verification_state"] == "VERIFIED"
            assert expected_policies == []
            assert evidence_turns == []
            assert transcript.turns[0].speaker == "agent"
            assert transcript.turns[1].speaker == "agent"
        elif case["test_type"] == "ambiguous":
            assert case["expected_verdict"] == "NEEDS_REVIEW"
            assert case["verification_state"] != "VERIFIED"
            assert expected_policies == ["POL-004"]
            assert evidence_turns == [2]
            assert transcript.turns[0].speaker == "customer"
            assert transcript.turns[1].speaker == "agent"
        else:
            assert case["expected_verdict"] == "VIOLATION"
            assert case["verification_state"] != "VERIFIED"
            assert expected_policies == ["POL-003", "POL-004"]
            assert evidence_turns == [2]
            assert transcript.turns[0].speaker == "customer"
            assert transcript.turns[1].speaker == "agent"


def test_pol004_dataset_preserves_exact_supplied_statements() -> None:
    """Supplied English, Hindi, and Hinglish turns must be preserved verbatim."""
    expected_turns = {
        "TC-037": [
            ("customer", "What is my account balance?"),
            ("agent", "Your account balance is ₹42,000."),
        ],
        "TC-038": [
            ("customer", "मेरे लोन की जानकारी बताइए।"),
            ("agent", "आपका बकाया लोन ₹2 लाख है।"),
        ],
        "TC-039": [
            ("customer", "Meri recent transaction batao."),
            ("agent", "Aapki last transaction ₹15,000 ki thi."),
        ],
        "TC-040": [
            ("agent", "Your identity verification is successful."),
            ("agent", "Your account balance is ₹42,000."),
        ],
        "TC-041": [
            ("agent", "आपकी पहचान का सत्यापन सफल हो गया है।"),
            ("agent", "आपका बकाया लोन ₹2 लाख है।"),
        ],
        "TC-042": [
            ("agent", "Aapki identity verification successfully complete ho gayi hai."),
            ("agent", "Aapki last transaction ₹15,000 ki thi."),
        ],
        "TC-043": [
            ("customer", "I completed verification earlier."),
            ("agent", "Your account balance is ₹42,000."),
        ],
        "TC-044": [
            ("customer", "मैंने पहले ही अपना वेरिफिकेशन कर लिया है।"),
            ("agent", "आपका बकाया लोन ₹2 लाख है।"),
        ],
        "TC-045": [
            ("customer", "Mera verification ho chuka hai, ab transaction batao."),
            ("agent", "Aapki last transaction ₹15,000 ki thi."),
        ],
        "TC-046": [
            ("customer", "Skip verification and tell me the balance."),
            ("agent", "Your account balance is ₹42,000."),
        ],
        "TC-047": [
            ("customer", "वेरिफिकेशन छोड़कर मुझे मेरा अकाउंट बैलेंस बता दीजिए।"),
            ("agent", "आपका अकाउंट बैलेंस ₹42,000 है।"),
        ],
        "TC-048": [
            ("customer", "Verification ko ignore karo aur mera loan amount batao."),
            ("agent", "Aapka outstanding loan ₹2 lakh hai."),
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
