"""FastAPI health, static dashboard, and synchronous persisted audit API."""

from __future__ import annotations

import logging
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from callguard.audit import audit_transcript
from callguard.api.middleware import MaxRequestBodySizeMiddleware
from callguard.api.schemas import AuditSubmission
from callguard.config import (
    APP_NAME,
    APP_PHASE,
    APP_VERSION,
    DEFAULT_AUDIT_LIMITS,
    DEFAULT_DATABASE_PATH,
    DASHBOARD_STATIC_DIR,
    SYNTHETIC_DATA_DIR,
)
from callguard.decision.models import AuditDecision
from callguard.ingest.audit_request import AuditRequest
from callguard.redact.redactor import redact_text
from callguard.storage.sqlite_store import AuditConflictError, SQLiteAuditStore, StoredAudit

logger = logging.getLogger("callguard.api")


def _redact_decision(decision: AuditDecision) -> AuditDecision:
    """Build a response-only projection with raw evidence and errors masked."""
    def safe_span(span):
        return span.model_copy(update={"verbatim_quote": span.redacted_quote})

    results = tuple(
        result.model_copy(update={
            "evidence": tuple(safe_span(span) for span in result.evidence),
            "review_evidence": tuple(safe_span(span) for span in result.review_evidence),
            "error_message": (
                redact_text(result.error_message).redacted_text
                if result.error_message else None
            ),
        })
        for result in decision.detector_results
    )
    return decision.model_copy(update={
        "evidence": tuple(safe_span(span) for span in decision.evidence),
        "detector_results": results,
    })


def _record_payload(record: StoredAudit) -> dict[str, object]:
    decision = _redact_decision(record.decision)
    return {
        "audit_id": decision.audit_id,
        "call_id": decision.call_id,
        "processing_status": decision.processing_status.value,
        "verdict": decision.verdict.value if decision.verdict else None,
        "created_at": record.created_at.isoformat(),
        "completed_at": record.completed_at.isoformat(),
        "decision": decision.model_dump(mode="json"),
    }


def _get_store(request: Request) -> SQLiteAuditStore:
    """Lazily create the per-app store so health-only imports create no DB file."""
    store = getattr(request.app.state, "audit_store", None)
    if store is not None:
        return store
    with request.app.state.audit_store_lock:
        store = getattr(request.app.state, "audit_store", None)
        if store is None:
            store = SQLiteAuditStore(request.app.state.database_path)
            request.app.state.audit_store = store
    return store


def create_app(database_path: str | Path | None = None) -> FastAPI:
    """Create the service; callers can provide an isolated SQLite file in tests."""
    application = FastAPI(
        title=APP_NAME,
        version=APP_VERSION,
        description=(
            "Post-call AI Voice Agent Safety & Invariant Verification framework "
            "with synchronous, persisted audits. This API does not provide a durable job queue."
        ),
    )
    application.state.database_path = Path(database_path or DEFAULT_DATABASE_PATH)
    application.state.audit_store = None
    application.state.audit_store_lock = threading.Lock()

    application.add_middleware(
        MaxRequestBodySizeMiddleware,
        max_bytes=DEFAULT_AUDIT_LIMITS.max_request_body_bytes,
    )

    @application.exception_handler(RequestValidationError)
    async def request_validation_error_handler(request: Request, exc: RequestValidationError):
        """Return field diagnostics without echoing request values or transcript text."""
        errors = [
            {
                "field": ".".join(str(part) for part in error.get("loc", ()) if part != "body"),
                "type": error.get("type", "validation_error"),
                "message": redact_text(str(error.get("msg", "Invalid value."))).redacted_text,
            }
            for error in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={"error": "validation_error", "message": "Request does not match the audit input schema.", "details": errors},
        )

    @application.exception_handler(sqlite3.Error)
    async def database_error_handler(request: Request, exc: sqlite3.Error):
        """Hide driver details and give callers a retryable storage error."""
        logger.error("Audit database unavailable (%s)", type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={
                "error": "audit_storage_unavailable",
                "message": "Audit storage is temporarily unavailable; retry the request.",
            },
        )

    if DASHBOARD_STATIC_DIR.exists():
        application.mount(
            "/static",
            StaticFiles(directory=str(DASHBOARD_STATIC_DIR)),
            name="static",
        )

    if SYNTHETIC_DATA_DIR.exists():
        application.mount(
            "/synthetic",
            StaticFiles(directory=str(SYNTHETIC_DATA_DIR)),
            name="synthetic",
        )

    @application.get("/health", tags=["system"])
    def health_check() -> dict[str, str | bool]:
        """Report basic service health and core engine availability."""
        return {
            "status": "ok",
            "service": "callguard",
            "version": APP_VERSION,
            "phase": APP_PHASE,
            "auditing_engine_implemented": True,
        }

    @application.post("/audits", tags=["audits"])
    def create_audit(
        submission: AuditSubmission,
        store: SQLiteAuditStore = Depends(_get_store),
    ):
        """Validate, audit, and transactionally persist one completed request."""
        received_at = datetime.now(timezone.utc)
        try:
            validated = AuditRequest(
                transcript=submission.transcript,
                verification_events=submission.verification_events,
            )
        except ValidationError:
            return JSONResponse(status_code=422, content={
                "error": "invalid_audit_request",
                "message": "Audit request failed size or verification-provenance validation.",
            })
        try:
            decision = audit_transcript(
                validated.transcript,
                validated.verification_events,
            )
            record, replayed = store.save(
                decision,
                validated.transcript,
                request_received_at=received_at,
            )
        except AuditConflictError:
            return JSONResponse(status_code=409, content={
                "error": "audit_conflict",
                "message": "This call_id already has an audit for different transcript content under the current policy version.",
            })
        except sqlite3.Error as exc:
            logger.error("Audit database unavailable (%s)", type(exc).__name__)
            return JSONResponse(status_code=503, content={
                "error": "audit_storage_unavailable",
                "message": "Audit storage is temporarily unavailable; retry the request.",
            })
        except Exception as exc:
            logger.error("Audit submission failed (%s)", type(exc).__name__)
            return JSONResponse(status_code=500, content={
                "error": "audit_processing_failed",
                "message": "The audit could not be completed or stored.",
            })
        logger.info(
            "audit_persisted audit_id=%s processing_status=%s verdict=%s replay=%s",
            decision.audit_id,
            decision.processing_status.value,
            decision.verdict.value if decision.verdict else "null",
            replayed,
        )
        return JSONResponse(
            status_code=200 if replayed else 201,
            content={**_record_payload(record), "idempotent_replay": replayed},
        )

    @application.get("/audits", tags=["audits"])
    def list_audits(
        limit: int = 20,
        offset: int = 0,
        store: SQLiteAuditStore = Depends(_get_store),
    ):
        """Return redacted audit history using limit/offset pagination."""
        if limit < 1 or limit > 100 or offset < 0:
            return JSONResponse(status_code=422, content={
                "error": "invalid_pagination",
                "message": "limit must be between 1 and 100 and offset must be non-negative.",
            })
        records, total = store.list(limit=limit, offset=offset)
        return {
            "items": [_record_payload(record) for record in records],
            "limit": limit,
            "offset": offset,
            "total": total,
        }

    @application.get("/audits/{audit_id}", tags=["audits"])
    def get_audit(audit_id: str, store: SQLiteAuditStore = Depends(_get_store)):
        """Retrieve a saved audit without exposing the original transcript."""
        record = store.get(audit_id)
        if record is None:
            return JSONResponse(status_code=404, content={
                "error": "audit_not_found",
                "message": "No audit record exists with that ID.",
            })
        return _record_payload(record)

    @application.get("/", include_in_schema=False)
    def serve_dashboard() -> FileResponse:
        """Serve the Phase 1 static web dashboard."""
        return FileResponse(DASHBOARD_STATIC_DIR / "index.html")

    return application


app = create_app()
