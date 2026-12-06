"""Dashboard assets consume only the existing redacted audit API contract."""

from pathlib import Path

from fastapi.testclient import TestClient

from callguard.api.app import create_app


def test_dashboard_assets_are_served_and_use_existing_audit_routes(tmp_path) -> None:
    app = create_app(tmp_path / "dashboard.sqlite3")
    with TestClient(app) as client:
        page = client.get("/")
        script = client.get("/static/app.js")
        styles = client.get("/static/styles.css")

    assert page.status_code == script.status_code == styles.status_code == 200
    assert 'id="call-id"' in page.text
    assert 'id="transcript-input"' in page.text
    assert 'href="/static/styles.css?v=redesign-1"' in page.text
    assert 'src="/static/app.js?v=redesign-1"' in page.text
    assert "/audits?limit=" in script.text
    assert '"/audits"' in script.text
    assert '"/audits/"' in script.text
    assert 'item.redacted_quote' in script.text
    assert "item.verbatim_quote" not in script.text
    assert "NEEDS_REVIEW" in script.text
    assert "processing !== \"COMPLETED\"" in script.text
    assert "() => loadAudit(record.audit_id)" in script.text
    assert "No audits have been saved yet." in script.text
    assert "Audit history is unavailable." in script.text
    assert "body && Array.isArray(body.details)" in script.text
    assert "submitButton.disabled = true" in script.text
    assert "pagination" in styles.text


def test_result_state_mapping_fails_closed_in_dashboard_source() -> None:
    """The rendered state derives SAFE only from a completed SAFE verdict."""
    source_path = Path(__file__).parents[2] / "src" / "callguard" / "dashboard" / "static" / "app.js"
    source = source_path.read_text(encoding="utf-8")

    assert 'if (status !== "COMPLETED")' in source
    assert 'if (verdict === "SAFE")' in source
    assert source.index('if (status !== "COMPLETED")') < source.index('if (verdict === "SAFE")')
    assert 'return { label: "Verdict unavailable", className: "incomplete" }' in source
    assert "This audit is not presented as SAFE." in source
