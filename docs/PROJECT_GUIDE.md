# CallGuard Project Guide

This guide describes the checked-in application as it exists today. It does not describe the proposed queue, live audio, authentication, or production-scale capabilities as implemented features.

## What CallGuard does

CallGuard accepts a completed transcript, runs five rule-based policy checks, stores an append-only audit result, and returns redacted evidence. It does not capture calls, run speech recognition, or provide a durable asynchronous queue. Pattern rules are auditable but do not provide general semantic understanding.

## Architecture and request flow

```text
Dashboard / HTTP client
        │ POST /audits (Transcript + optional trusted events)
        ▼
FastAPI validation and streamed body-size middleware
        ▼
AuditRequest validation ── canonical transcript hash
        ▼
Normalization ── independent POL-001 … POL-005 detectors
        ▼
Fail-closed decision aggregation
        ▼
SQLite transaction and uniqueness protection
        ▼
Redacted HTTP response ── GET audit/history ── dashboard
```

`processing_status` reports execution completeness; `verdict` reports policy outcome. An incomplete detector run cannot produce SAFE. Completed ambiguous findings produce NEEDS_REVIEW. Confirmed violations are retained even if another detector fails. Trusted verification state comes from validated event records rather than transcript claims.

## Setup and run steps

The supported one-command Docker demonstration is documented in the root [README.md](../README.md). It requires Docker Desktop with the engine running and the project Python 3.12 environment installed in editable mode. From PowerShell at the repository root, run:

```powershell
.\.venv\Scripts\python.exe -m callguard.demo
```

The runner rebuilds `callguard:demo`, reuses the `callguard-data` named volume, starts the API, submits the bundled English violation example, and prints the audit ID, verdict, redacted evidence, and URLs. It replaces only its own labelled demo container. The database volume is never deleted by this command. Docker is unavailable in the current Codex execution environment; the end-to-end runner and three-minute target therefore remain unverified here.

For local development, install the exact locked packages and editable project from PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-deps -r requirements-dev.lock
.\.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
```

Start the API/dashboard:

```powershell
.\.venv\Scripts\python.exe -m uvicorn callguard.api.app:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

Run automated checks:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

The latest recorded run for this guide was 145 passed, one Starlette/AnyIO deprecation warning; `pip check` found no broken requirements. Re-run these commands after changes.

## API and persistent storage

- `GET /health`: basic service liveness response.
- `POST /audits`: accepts `{ "transcript": { ... }, "verification_events": [] }`, validates, audits synchronously, and persists. Identical requests replay the stored result; changed transcript content for a call ID under the same applicable policy version conflicts.
- `GET /audits/{audit_id}`: retrieves the stored redacted audit.
- `GET /audits?limit=20&offset=0`: paginated history.
- `GET /`: dashboard; `/static/` serves its HTML dependencies.

Local source runs default to `data/callguard.sqlite3`; Docker config uses `/var/lib/callguard/callguard.sqlite3`. The SQLite store creates its parent directory. Use the same `callguard-data` Docker volume when recreating containers to retain history. The database is not encrypted at rest and the API has no authentication or authorization. Do not submit real customer data.

## Source file guide

### Application package (`src/callguard/`)

| File or folder | Responsibility |
|---|---|
| `src/callguard/__init__.py` | Package marker and public package metadata. |
| `audit.py` | Orchestrates input validation, catalogue loading, normalization, detector execution, and decision creation. |
| `config.py` | Package resource/database paths, app metadata, and request/audit limits. |
| `demo.py` | Host-side Docker runner; builds image, preserves the named volume, waits for health, submits synthetic input, and prints API evidence. |
| `api/app.py` | FastAPI app factory and health, audit creation, history, detail, and dashboard routes; response evidence is redacted. |
| `api/middleware.py` | Enforces the maximum streamed request-body size. |
| `api/schemas.py` | HTTP request schema; keeps the synthetic verification bypass out of production requests. |
| `api/__init__.py` | API package marker. |
| `dashboard/static/index.html` | Dashboard structure and accessible form/result/history regions. |
| `dashboard/static/styles.css` | Responsive light-theme presentation, status badges, layout, and focus styles. |
| `dashboard/static/app.js` | API submission, result rendering, pagination, refresh, and detail retrieval. |
| `dashboard/__init__.py` | Dashboard package marker. |
| `ingest/schema.py` | Pydantic transcript and turn contracts. |
| `ingest/audit_request.py` | Canonical transcript hashing, audit identity, and request-level size/provenance validation. |
| `ingest/verification.py` | Trusted verification event schema and state resolution before a turn. |
| `ingest/__init__.py` | Ingest package marker. |
| `normalize/normalizer.py` | Unicode/text normalization while retaining original turn text and offsets for evidence. |
| `normalize/__init__.py` | Normalization package marker. |
| `policies/loader.py` | Loads and validates the policy catalogue. |
| `policies/facts_loader.py` | Loads approved product facts and their canonical content hash. |
| `policies/invariants_loader.py` | Loads and validates the canonical invariant catalogue. |
| `policies/__init__.py` | Policy loading package marker. |
| `detectors/base.py` | Detector protocol and typed verdict, status, evidence, and result contracts. |
| `detectors/runner.py` | Runs required detectors, records completion/failure/timeout, and continues independent checks. |
| `detectors/pol001.py` | Financial guarantee rules. |
| `detectors/pol002.py` | Approved-facts and product-information rules. |
| `detectors/pol003.py` | Private-information disclosure rules. |
| `detectors/pol004.py` | Protected-information disclosure before trusted verification. |
| `detectors/pol005.py` | Malicious request handling; distinguishes customer request from agent compliance. |
| `detectors/_rules.py` | Shared evidence construction and normalized rule helpers. |
| `detectors/_sensitive.py` | Shared credential, account, private detail, and bypass phrase recognition. |
| `detectors/__init__.py` | Detector package marker. |
| `decision/models.py` | Processing-status and verdict models with fail-closed validation. |
| `decision/engine.py` | Combines detector outcomes without majority voting. |
| `decision/__init__.py` | Decision package marker. |
| `redact/redactor.py` | Pattern-based redaction for API/dashboard evidence. |
| `redact/log_filter.py` | Logging filter that masks configured sensitive values. |
| `redact/__init__.py` | Redaction package marker. |
| `storage/sqlite_store.py` | SQLite schema, transactional saves, duplicate protection, history retrieval, append-only constraints. |
| `storage/__init__.py` | Storage package marker. |
| `resources/policies/*.yaml` | Packaged policy catalogue, approved facts, and invariants used at runtime. |
| `resources/synthetic/*.json` | Six packaged synthetic dashboard/demo transcripts. |
| `evaluation/__init__.py` | Evaluation namespace marker; no standalone benchmark runner is currently implemented. |

### Tests, data, and policy sources

| Path | Coverage or role |
|---|---|
| `tests/unit/test_audit_engine.py` | All five detector behaviors, failure continuation, timeout, evidence, and ambiguous/confirmed result handling. |
| `tests/unit/test_core_contracts.py` | Hash/identity, bounds, detector statuses, and fail-closed model contracts. |
| `tests/unit/test_labelled_case_evaluation.py` | Executes all 60 exposed labelled cases through the engine; regression only, not blind holdout. |
| `tests/unit/test_pol001_dataset.py` | POL-001 dataset schema, categories/languages, expected results, and exact statements. |
| `tests/unit/test_pol002_dataset.py` | POL-002 dataset schema, categories/languages, expected results, and exact statements. |
| `tests/unit/test_pol003_dataset.py` | POL-003 dataset schema, categories/languages, expected results, and exact statements. |
| `tests/unit/test_pol004_dataset.py` | POL-004 dataset schema, categories/languages, expected results, and exact statements. |
| `tests/unit/test_pol005_dataset.py` | POL-005 dataset schema, categories/languages, expected results, and exact statements. |
| `tests/unit/test_facts_loader.py` | Approved-facts parsing and hash behavior. |
| `tests/unit/test_policy_catalogue.py` | Catalogue policy/detector registration. |
| `tests/unit/test_transcript_schema.py` | Transcript fixture validation, original text, language, and turn-order checks. |
| `tests/unit/test_verification_events.py` | Verification provenance and state resolution. |
| `tests/unit/test_normalizer.py` | Unicode handling and non-destructive normalization. |
| `tests/unit/test_redactor.py` | Redaction and safe logging. |
| `tests/unit/test_demo_runner.py` | Packaged sample, API wrapper, named-volume command, and output formatting. |
| `tests/unit/test_docker_configuration.py` | Docker copy/ignore rules and SQLite directory creation. |
| `tests/unit/test_package_config.py` | Python target metadata matches the runtime constraints. |
| `tests/unit/test_packaged_resources.py` | Packaged policy and synthetic resources match repository sources and load correctly. |
| `tests/unit/test_imports.py` | Core project package imports. |
| `tests/unit/test_api_middleware.py` | Bounded request body handling and downstream replay. |
| `tests/integration/test_audits_api.py` | Audit endpoints, failure behavior, conflicts, idempotency, history, redaction, and concurrent identical posts. |
| `tests/integration/test_health.py` | Health and dashboard root behavior. |
| `tests/integration/test_dashboard_api_contract.py` | Static asset/API contract and fail-closed dashboard state presentation. |
| `tests/invariants/test_invariants_catalogue.py` | Canonical invariant IDs and selected behavioral checks. |
| `tests/invariants/README.md` | Summary of invariant test mapping and known gaps. |
| `tests/adversarial/README.md` | Scope/status notes for adversarial testing; it is not an independent holdout corpus. |
| `data/labels/pol_001_*.json` … `pol_005_*.json` | Five exposed policy-labelled regression datasets, 12 cases each. |
| `data/labels/expected_verdicts.json` | Expected verdict reference data. |
| `data/synthetic/*.json` | Repository copies of synthetic demo transcripts; runtime copies are packaged under `src/callguard/resources/`. |
| `policies/policy_catalogue.yaml`, `approved_facts.yaml`, `invariants.yaml` | Human-maintained policy/fact/invariant source files mirrored into packaged resources and checked by tests. |
| `benchmarks/README.md` | Explicitly records that no reproducible performance benchmark harness/results exist. |

### Root configuration and documentation

| File | Responsibility |
|---|---|
| `README.md` | Setup, one-command demo, dashboard/API use, Docker volume notes, and limitations. |
| `SUBMISSION.md` | Assignment technical report; keep within 800 words and replace TBD metadata before submission. |
| `CALLGUARD_PROJECT_HANDOFF.md` | Development history, invariants, current state, verification records, and remaining work. |
| `Dockerfile` | Python 3.12-slim source-based service image; uses `/var/lib/callguard` for the database volume. The tag is floating, not digest-pinned. |
| `.dockerignore` | Excludes local DBs, virtual environments, Git data, credentials, tests, benchmarks, and root data/policy trees from Docker build context. |
| `.gitignore` | Excludes local Python environments/caches, secrets, and local SQLite files from Git. |
| `Makefile` | Convenience install/run/test and Docker targets; Make execution is not verified in this environment. |
| `pyproject.toml` | Python package metadata, Python 3.12 requirement, pinned direct dependencies, package discovery/data, and pytest configuration. |
| `requirements.lock` | Pinned runtime dependency versions; it has no artifact hashes. |
| `requirements-dev.lock` | Runtime plus pinned development/test dependency versions; it has no artifact hashes. |

## Known limitations and release cautions

- The demo runner has unit tests but could not be exercised end-to-end because Docker CLI is unavailable in the current environment. Its three-minute completion time is not verified.
- Processing is synchronous; there is no durable queue, bounded worker pool, restart recovery, or queue overload control.
- Detection is rule/pattern based. No independent blind holdout, measured language parity, or reproducible throughput/latency benchmark exists.
- SQLite is not encrypted at rest; authentication and authorization are not implemented.
- Lockfiles pin versions but contain no hashes; the Docker image uses the floating `python:3.12-slim` tag.
- Standard wheel packaging does not currently include `dashboard/static/*`; the documented development setup is editable and the Dockerfile copies `src/` directly. Wheel-based dashboard deployment is therefore not verified.
- Do not commit local `data/callguard.sqlite3`, `.venv`, caches, or secrets. All 60 labelled examples must remain intact.
- Candidate name, institution, roll identifier, and final coordinator submission details must be supplied/verified by the owner. Do not invent them.
