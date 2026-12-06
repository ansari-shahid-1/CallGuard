"""Regression tests for the documented Docker demo workflow."""

from __future__ import annotations

import json

from callguard.demo import (
    DEMO_LABEL,
    IMAGE_TAG,
    VOLUME_NAME,
    docker_run_command,
    format_audit_result,
    load_sample_transcript,
    make_submission,
)


def test_demo_uses_existing_packaged_violation_sample() -> None:
    transcript = load_sample_transcript()

    assert transcript.call_id == "CALL-SYN-EN-002"
    assert len(transcript.turns) == 2
    assert "guarantee" in transcript.turns[1].text.lower()


def test_submission_wraps_transcript_and_uses_run_scoped_call_id() -> None:
    transcript = load_sample_transcript()

    payload = make_submission(transcript, "abc123")

    assert payload["transcript"]["call_id"] == "CALLGUARD-DEMO-abc123"
    assert payload["transcript"]["turns"] == transcript.model_dump(mode="json")["turns"]
    assert set(payload) == {"transcript"}


def test_docker_run_reuses_named_volume_and_marks_owned_container() -> None:
    command = docker_run_command()

    assert IMAGE_TAG in command
    assert "--mount" in command
    assert f"type=volume,source={VOLUME_NAME},target=/var/lib/callguard" in command
    assert f"{DEMO_LABEL}=true" in command
    assert not any("volume rm" in item for item in command)


def test_result_output_keeps_status_and_verdict_separate_and_uses_api_evidence() -> None:
    payload = {
        "audit_id": "audit-1",
        "call_id": "CALLGUARD-DEMO-abc123",
        "processing_status": "COMPLETED",
        "verdict": "VIOLATION",
        "decision": {"evidence": [{"policy_id": "POL-001", "turn_number": 2,
                                     "verbatim_quote": "I can guarantee approval."}]},
    }

    output = json.loads(format_audit_result(payload, "http://127.0.0.1:12345"))

    assert output["processing_status"] == "COMPLETED"
    assert output["verdict"] == "VIOLATION"
    assert output["evidence"][0]["policy_id"] == "POL-001"
    assert output["audit_url"].endswith("/audits/audit-1")
