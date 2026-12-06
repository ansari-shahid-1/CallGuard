"""Integration smoke tests for the Phase 1 FastAPI application."""

from fastapi.testclient import TestClient

from callguard.api.app import app

client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    """GET /health should report the available in-process audit engine."""
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "callguard"
    assert payload["auditing_engine_implemented"] is True


def test_dashboard_root_serves_audit_workflow() -> None:
    """GET / serves the post-call submission, results, and history UI."""
    response = client.get("/")
    assert response.status_code == 200
    assert "CallGuard" in response.text
    assert 'id="audit-form"' in response.text
    assert 'id="result-content"' in response.text
    assert 'id="history-list"' in response.text
    assert "does not listen to or transcribe live audio" in response.text
