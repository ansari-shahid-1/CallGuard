"""Append-only SQLite persistence for completed audit attempts."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from callguard.decision.models import AuditDecision
from callguard.ingest.audit_request import compute_transcript_hash
from callguard.ingest.schema import Transcript


class AuditConflictError(Exception):
    """Raised when a call ID is reused with changed transcript content."""


@dataclass(frozen=True)
class StoredAudit:
    decision: AuditDecision
    created_at: datetime
    completed_at: datetime


class SQLiteAuditStore:
    """Small transaction-based store; each method uses its own SQLite connection."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10.0, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 10000")
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        with closing(self._connect()) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS audits (
                    audit_id TEXT PRIMARY KEY,
                    call_id TEXT NOT NULL,
                    transcript_hash TEXT NOT NULL,
                    policy_catalogue_version TEXT NOT NULL,
                    approved_facts_version TEXT NOT NULL,
                    approved_facts_hash TEXT NOT NULL,
                    processing_status TEXT NOT NULL,
                    verdict TEXT,
                    decision_json TEXT NOT NULL,
                    original_transcript_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    completed_at TEXT NOT NULL,
                    UNIQUE (
                        call_id,
                        transcript_hash,
                        policy_catalogue_version,
                        approved_facts_version,
                        approved_facts_hash
                    )
                );
                CREATE INDEX IF NOT EXISTS idx_audits_call_policy
                    ON audits(call_id, policy_catalogue_version);
                CREATE INDEX IF NOT EXISTS idx_audits_created_at
                    ON audits(created_at DESC);
                CREATE TRIGGER IF NOT EXISTS audits_no_update
                BEFORE UPDATE ON audits
                BEGIN
                    SELECT RAISE(ABORT, 'audit records are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS audits_no_delete
                BEFORE DELETE ON audits
                BEGIN
                    SELECT RAISE(ABORT, 'audit records are append-only');
                END;
                """
            )

    @staticmethod
    def _timestamp(value: datetime | None = None) -> str:
        value = value or datetime.now(timezone.utc)
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat()

    @staticmethod
    def _decode(row: sqlite3.Row) -> StoredAudit:
        return StoredAudit(
            decision=AuditDecision.model_validate_json(row["decision_json"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            completed_at=datetime.fromisoformat(row["completed_at"]),
        )

    def save(
        self,
        decision: AuditDecision,
        transcript: Transcript,
        *,
        request_received_at: datetime | None = None,
    ) -> tuple[StoredAudit, bool]:
        """Atomically insert an audit or return its existing identical record.

        Returns ``(record, replayed)``. The original transcript is stored in its
        own column and is never included in API-facing record projections.
        """
        if decision.call_id != transcript.call_id:
            raise ValueError("Decision call_id does not match the stored transcript.")
        if decision.transcript_hash != compute_transcript_hash(transcript):
            raise ValueError("Decision transcript_hash does not match the stored transcript.")
        created_at = self._timestamp(request_received_at)
        completed_at = self._timestamp()
        transcript_json = json.dumps(
            transcript.model_dump(mode="json"),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        identity = (
            decision.call_id,
            decision.transcript_hash,
            decision.policy_catalogue_version,
            decision.approved_facts_version,
            decision.approved_facts_sha256,
        )
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                """SELECT * FROM audits WHERE call_id = ? AND transcript_hash = ?
                   AND policy_catalogue_version = ? AND approved_facts_version = ?
                   AND approved_facts_hash = ?""",
                identity,
            ).fetchone()
            if existing is not None:
                connection.commit()
                return self._decode(existing), True

            changed_content = connection.execute(
                """SELECT audit_id FROM audits
                   WHERE call_id = ? AND policy_catalogue_version = ?
                     AND transcript_hash <> ? LIMIT 1""",
                (decision.call_id, decision.policy_catalogue_version, decision.transcript_hash),
            ).fetchone()
            if changed_content is not None:
                connection.rollback()
                raise AuditConflictError(
                    "call_id already has an audit with different transcript content under this policy version"
                )

            connection.execute(
                """INSERT INTO audits (
                    audit_id, call_id, transcript_hash, policy_catalogue_version,
                    approved_facts_version, approved_facts_hash, processing_status,
                    verdict, decision_json, original_transcript_json, created_at, completed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    decision.audit_id,
                    decision.call_id,
                    decision.transcript_hash,
                    decision.policy_catalogue_version,
                    decision.approved_facts_version,
                    decision.approved_facts_sha256,
                    decision.processing_status.value,
                    decision.verdict.value if decision.verdict else None,
                    decision.model_dump_json(),
                    transcript_json,
                    created_at,
                    completed_at,
                ),
            )
            connection.commit()
            row = connection.execute(
                "SELECT * FROM audits WHERE audit_id = ?", (decision.audit_id,)
            ).fetchone()
            return self._decode(row), False
        except sqlite3.IntegrityError:
            connection.rollback()
            # The unique constraint is the final arbiter even if another writer wins.
            row = connection.execute(
                """SELECT * FROM audits WHERE call_id = ? AND transcript_hash = ?
                   AND policy_catalogue_version = ? AND approved_facts_version = ?
                   AND approved_facts_hash = ?""",
                identity,
            ).fetchone()
            if row is not None:
                return self._decode(row), True
            raise
        finally:
            connection.close()

    def get(self, audit_id: str) -> StoredAudit | None:
        with closing(self._connect()) as connection:
            row = connection.execute("SELECT * FROM audits WHERE audit_id = ?", (audit_id,)).fetchone()
            return self._decode(row) if row is not None else None

    def list(self, *, limit: int = 20, offset: int = 0) -> tuple[list[StoredAudit], int]:
        with closing(self._connect()) as connection:
            total = int(connection.execute("SELECT COUNT(*) FROM audits").fetchone()[0])
            rows = connection.execute(
                "SELECT * FROM audits ORDER BY created_at DESC, audit_id DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
            return [self._decode(row) for row in rows], total
