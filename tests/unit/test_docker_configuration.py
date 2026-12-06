"""Guard Docker against copying local state or omitting the data volume."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).parents[2]


def test_dockerfile_copies_only_declared_runtime_inputs() -> None:
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    copy_lines = [
        line.strip()
        for line in dockerfile.splitlines()
        if line.strip().upper().startswith("COPY ")
    ]

    assert copy_lines == [
        "COPY pyproject.toml README.md requirements.lock ./",
        "COPY src ./src",
    ]
    assert "CALLGUARD_DATABASE_PATH=/var/lib/callguard/callguard.sqlite3" in dockerfile
    assert 'VOLUME ["/var/lib/callguard"]' in dockerfile


def test_dockerignore_excludes_repository_data_and_local_state() -> None:
    dockerignore = (ROOT / ".dockerignore").read_text(encoding="utf-8")
    patterns = {line.strip() for line in dockerignore.splitlines() if line.strip()}

    assert "data/" in patterns
    assert ".git/" in patterns
    assert ".venv/" in patterns
    assert ".env" in patterns
    assert "SUBMISSION.md" in patterns
    assert "CALLGUARD_PROJECT_HANDOFF.md" in patterns
    assert "requirements-dev.lock" in patterns
    assert "*.sqlite3" in patterns
    assert "*.db" in patterns


def test_sqlite_store_creates_missing_parent_directory(tmp_path: Path) -> None:
    from callguard.storage.sqlite_store import SQLiteAuditStore

    database = tmp_path / "mounted-volume" / "nested" / "audits.sqlite3"
    store = SQLiteAuditStore(database)

    assert database.parent.is_dir()
    assert store.list(limit=10, offset=0) == ([], 0)
