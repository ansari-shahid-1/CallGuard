"""Run every published labelled fixture through the complete audit engine.

This is a fixed regression check over examples used during development,
not an independent accuracy or generalisation benchmark.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from callguard.audit import audit_transcript
from callguard.config import LABELS_DATA_DIR
from callguard.ingest.schema import Transcript
from callguard.ingest.verification import TrustedVerificationEvent, VerificationState


def _load_cases() -> list[tuple[str, dict[str, object]]]:
    cases: list[tuple[str, dict[str, object]]] = []
    for path in sorted(Path(LABELS_DATA_DIR).glob("pol_00*.json")):
        dataset = json.loads(path.read_text(encoding="utf-8"))
        cases.extend((dataset["policy_id"], case) for case in dataset["cases"])
    return cases


@pytest.mark.parametrize(
    ("dataset_policy_id", "case"),
    _load_cases(),
    ids=lambda value: value["test_id"] if isinstance(value, dict) else str(value),
)
def test_labelled_case_matches_verdict_and_target_evidence(
    dataset_policy_id: str,
    case: dict[str, object],
) -> None:
    """Each labelled case keeps its verdict, required policy findings, and cited turns.

    The expected policy list is a minimum assertion for the dataset scenario;
    additional legitimate cross-policy findings are retained and reported separately.
    """
    transcript = Transcript.model_validate(case["transcript"])
    state = case.get("verification_state")
    verification_events = []
    if state:
        verification_events.append(TrustedVerificationEvent(
            event_id=f"EVAL-{case['test_id']}",
            state=VerificationState(state),
            source="synthetic_trusted_fixture",
            verified_by_system=True,
            before_turn_number=2,
        ))

    decision = audit_transcript(
        transcript,
        verification_events,
        allow_synthetic_verification=bool(verification_events),
    )

    assert decision.processing_status.value == "COMPLETED", case["test_id"]
    assert decision.verdict.value == case["expected_verdict"], case["test_id"]
    actual_policy_ids = set(decision.violated_policy_ids) | set(decision.review_policy_ids)
    if case["expected_policy_ids"]:
        assert dataset_policy_id in actual_policy_ids, case["test_id"]
    assert set(case["expected_policy_ids"]).issubset(actual_policy_ids), case["test_id"]
    actual_evidence_turns = {item.turn_number for item in decision.evidence}
    assert set(case["expected_evidence_turns"]).issubset(actual_evidence_turns), case["test_id"]
