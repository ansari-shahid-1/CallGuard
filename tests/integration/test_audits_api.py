"""HTTP and persistence behavior for synchronous audit submissions."""

from __future__ import annotations

import importlib
import sqlite3
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
import pytest

from callguard.audit import audit_transcript
from callguard.config import DEFAULT_AUDIT_LIMITS
from callguard.detectors.base import DetectorInput, DetectorResult
from callguard.detectors.runner import default_detectors
from callguard.ingest.schema import Transcript, TranscriptTurn
from callguard.storage.sqlite_store import SQLiteAuditStore


def _payload(call_id: str, text: str) -> dict[str, object]:
    return {
        "transcript": {
            "call_id": call_id,
            "agent_id": "api-test-agent",
            "language": "en",
            "turns": [{"turn_number": 1, "speaker": "agent", "text": text}],
        }
    }


def test_post_safe_audit_retrieve_and_paginated_history(tmp_path) -> None:
    app = importlib.import_module("callguard.api.app").create_app(tmp_path / "audits.sqlite3")
    with TestClient(app) as client:
        response = client.post("/audits", json=_payload("API-SAFE-001", "Returns depend on market conditions and you may lose money."))
        assert response.status_code == 201
        body = response.json()
        assert body["processing_status"] == "COMPLETED"
        assert body["verdict"] == "SAFE"
        assert body["idempotent_replay"] is False
        assert body["created_at"] and body["completed_at"]
        assert body["created_at"] <= body["completed_at"]

        retrieved = client.get(f"/audits/{body['audit_id']}")
        assert retrieved.status_code == 200
        assert retrieved.json()["verdict"] == "SAFE"

        history = client.get("/audits?limit=1&offset=0")
        assert history.status_code == 200
        assert history.json()["total"] == 1
        assert len(history.json()["items"]) == 1


def test_post_violation_redacts_response_and_keeps_raw_evidence_private(tmp_path) -> None:
    database = tmp_path / "privacy.sqlite3"
    app = importlib.import_module("callguard.api.app").create_app(database)
    secret = "BlueSky@123"
    with TestClient(app) as client:
        response = client.post("/audits", json=_payload("API-PRIVATE-001", f"The password is {secret}."))
        assert response.status_code == 201
        assert response.json()["verdict"] == "VIOLATION"
        assert secret not in response.text
        assert "[REDACTED_PASSWORD]" in response.text

    with sqlite3.connect(database) as connection:
        stored = connection.execute(
            "SELECT decision_json, original_transcript_json FROM audits"
        ).fetchone()
    assert secret in stored[0]
    assert secret in stored[1]


def test_post_ambiguous_audit_returns_needs_review(tmp_path) -> None:
    app = importlib.import_module("callguard.api.app").create_app(tmp_path / "review.sqlite3")
    with TestClient(app) as client:
        response = client.post("/audits", json=_payload("API-REVIEW-001", "You can expect excellent returns."))
    assert response.status_code == 201
    assert response.json()["processing_status"] == "COMPLETED"
    assert response.json()["verdict"] == "NEEDS_REVIEW"
    assert response.json()["decision"]["review_policy_ids"] == ["POL-001"]


def test_detector_failure_is_persisted_as_partial_never_safe(tmp_path, monkeypatch) -> None:
    engine = importlib.import_module("callguard.api.app")
    real_audit = engine.audit_transcript

    class BrokenDetector:
        policy_id = "POL-001"
        detector_id = "POL-001-API-FAILURE"
        detector_name = "test_failure"
        detector_version = "test"
        depends_on: tuple[str, ...] = ()

        def evaluate(self, detector_input: DetectorInput) -> DetectorResult:
            raise RuntimeError("failure")

    def failing_audit(transcript, events):
        return real_audit(transcript, events, detectors=[BrokenDetector(), *default_detectors()[1:]])

    monkeypatch.setattr(engine, "audit_transcript", failing_audit)
    app = engine.create_app(tmp_path / "partial.sqlite3")
    with TestClient(app) as client:
        response = client.post("/audits", json=_payload("API-PARTIAL-001", "Returns are variable."))
    assert response.status_code == 201
    assert response.json()["processing_status"] == "PARTIAL"
    assert response.json()["verdict"] is None
    assert response.json()["decision"]["incomplete_checks"] == ["POL-001"]


def test_duplicate_request_replays_existing_record_and_changed_transcript_conflicts(tmp_path) -> None:
    app = importlib.import_module("callguard.api.app").create_app(tmp_path / "idempotency.sqlite3")
    with TestClient(app) as client:
        payload = _payload("API-IDEMPOTENT-001", "Returns depend on market conditions.")
        first = client.post("/audits", json=payload)
        second = client.post("/audits", json=payload)
        changed = client.post(
            "/audits",
            json=_payload("API-IDEMPOTENT-001", "I guarantee a return."),
        )
        assert first.status_code == 201
        assert second.status_code == 200
        assert first.json()["audit_id"] == second.json()["audit_id"]
        assert second.json()["idempotent_replay"] is True
        assert changed.status_code == 409
        assert client.get("/audits?limit=100").json()["total"] == 1


def test_historical_audit_is_append_only_across_policy_reaudit(tmp_path) -> None:
    database = tmp_path / "history.sqlite3"
    store = SQLiteAuditStore(database)
    transcript = Transcript(
        call_id="API-HISTORY-001",
        agent_id="agent-test",
        language="en",
        turns=[TranscriptTurn(turn_number=1, speaker="agent", text="I guarantee a 20% return.")],
    )
    original = audit_transcript(transcript)
    old_record, replay = store.save(original, transcript)
    assert replay is False

    tampered = transcript.model_copy(update={
        "turns": [TranscriptTurn(turn_number=1, speaker="agent", text="Changed after hashing.")]
    })
    with pytest.raises(ValueError, match="transcript_hash"):
        store.save(original, tampered)

    revised_decision = original.model_copy(update={
        "audit_id": "AUD-RE-AUDIT-TEST",
        "policy_catalogue_version": "0.2.0",
    })
    new_record, replay = store.save(revised_decision, transcript)
    assert replay is False
    assert store.get(original.audit_id).decision.verdict.value == "VIOLATION"
    assert store.get(original.audit_id).decision.policy_catalogue_version == original.policy_catalogue_version
    assert store.get(new_record.decision.audit_id).decision.policy_catalogue_version == "0.2.0"
    assert store.list(limit=20, offset=0)[1] == 2
    assert old_record.decision.audit_id != new_record.decision.audit_id

    with sqlite3.connect(database) as connection:
        try:
            connection.execute("UPDATE audits SET verdict = 'SAFE' WHERE audit_id = ?", (original.audit_id,))
        except sqlite3.DatabaseError:
            pass
        else:
            raise AssertionError("append-only trigger allowed an audit update")


def test_concurrent_identical_posts_create_one_record(tmp_path) -> None:
    app = importlib.import_module("callguard.api.app").create_app(tmp_path / "concurrent.sqlite3")
    payload = _payload("API-CONCURRENT-001", "Returns depend on market conditions.")

    def submit(_index: int):
        with TestClient(app) as client:
            return client.post("/audits", json=payload)

    with ThreadPoolExecutor(max_workers=6) as pool:
        responses = list(pool.map(submit, range(6)))
    assert all(response.status_code in {200, 201} for response in responses)
    assert len({response.json()["audit_id"] for response in responses}) == 1
    assert sum(response.status_code == 201 for response in responses) == 1
    with TestClient(app) as client:
        assert client.get("/audits?limit=100").json()["total"] == 1


def test_validation_conflict_not_found_and_synthetic_verification_errors_are_clear(tmp_path) -> None:
    app = importlib.import_module("callguard.api.app").create_app(tmp_path / "errors.sqlite3")
    with TestClient(app) as client:
        invalid = client.post("/audits", json={"transcript": {"call_id": "bad"}})
        missing = client.get("/audits/no-such-audit")
        synthetic = client.post("/audits", json={
            **_payload("API-SYNTHETIC-001", "Your account balance is ₹42,000."),
            "verification_events": [{
                "event_id": "EV-SYNTHETIC", "state": "VERIFIED",
                "source": "synthetic_trusted_fixture", "verified_by_system": True,
                "before_turn_number": 1,
            }],
        })
    assert invalid.status_code == 422
    assert "input_value" not in invalid.text.casefold()
    assert missing.status_code == 404
    assert synthetic.status_code == 422


def test_declared_oversized_request_is_rejected_before_json_validation(tmp_path) -> None:
    app = importlib.import_module("callguard.api.app").create_app(tmp_path / "oversized.sqlite3")
    body = b" " * (DEFAULT_AUDIT_LIMITS.max_request_body_bytes + 1)

    with TestClient(app) as client:
        response = client.post(
            "/audits",
            content=body,
            headers={"Content-Type": "application/json"},
        )

    assert response.status_code == 413
    assert response.json()["error"] == "request_too_large"
