# CallGuard

**CallGuard** is an AI Voice Agent Safety & Invariant Verification framework for **post-call auditing** of completed AI voice-agent conversation transcripts against written safety policies.

> **Important:** CallGuard is **not** a live voice chatbot. It is a post-call transcript auditing system.

For the request flow, architecture, and file-by-file source/test guide, see [docs/PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md).

## Current Scope: Rule-Based Audit API, SQLite Storage, and Dashboard

The repository includes the original project foundation, an in-process rule-based engine, a synchronous HTTP API, and persistent SQLite audit history:
- Modular Python package structure under `src/callguard/`
- Canonical JSON transcript schema (`en`, `hi`, `hinglish`) that preserves verbatim original text
- Versioned YAML policy catalogue (`POL-001` through `POL-005`) and approved facts
- Rule-based detectors for guarantees, SmartLoan fact mismatches, private disclosures, pre-verification disclosures, and malicious-instruction compliance
- Detector runner with explicit completion, failure, timeout, and skipped statuses
- Fail-closed decision aggregation with grounded turn evidence and `SAFE`, `VIOLATION`, or `NEEDS_REVIEW` verdicts
- `POST /audits`, `GET /audits/{audit_id}`, and paginated `GET /audits`
- SQLite transactions and uniqueness constraints for idempotency; historical rows are append-only
- Default API evidence and detector error messages use the existing redaction rules
- Synthetic labelled transcript fixtures (`safe`, `violation`, and `ambiguous` / `NEEDS_REVIEW`)
- FastAPI backend exposing health, audit submission/retrieval/history, and the connected dashboard
- HTML/CSS/JS dashboard connected to audit submission, result retrieval, and paginated history endpoints
- Automated tests for contracts, detector failures, invariants, API behavior, dashboard assets, and the 60 fixed labelled regression cases

The detectors use configured phrase and value patterns. They do not provide general semantic understanding or measured language parity.

## Technology Stack

- **Language:** Python 3.12.x (the package metadata and lock files target Python 3.12)
- **Backend:** FastAPI, Uvicorn
- **Validation:** Pydantic
- **Configuration:** YAML (`PyYAML`)
- **Frontend:** Plain HTML, CSS, and JavaScript
- **Testing:** Pytest + HTTPX (`TestClient`)
- **Containerization / Task Runner:** Docker, Make

## Folder Structure

```text
CallGuard/
├── README.md
├── SUBMISSION.md
├── Dockerfile
├── Makefile
├── pyproject.toml
├── requirements.lock
├── requirements-dev.lock
├── src/
│   └── callguard/
│       ├── __init__.py
│       ├── config.py
│       ├── api/            # FastAPI health and audit endpoints
│       ├── dashboard/      # Plain HTML/CSS/JS audit dashboard
│       ├── ingest/         # Pydantic transcript schema
│       ├── normalize/      # Evidence-preserving normalization
│       ├── policies/       # YAML policy catalogue loader
│       ├── detectors/      # Rule-based POL-001 through POL-005 + runner
│       ├── decision/       # Fail-closed result aggregation
│       ├── redact/         # Pattern-based sensitive-value redaction
│       ├── storage/        # Append-only SQLite audit records
│       └── evaluation/     # Namespace only; no benchmark runner yet
├── policies/
│   ├── policy_catalogue.yaml
│   └── approved_facts.yaml
├── data/
│   ├── synthetic/          # Synthetic en, hi, and hinglish transcripts
│   └── labels/             # Fixed labelled regression set (60 cases)
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── invariants/
│   └── adversarial/
└── benchmarks/
```

## Transcript JSON Format

Each completed call transcript is represented as JSON with:
- `call_id` (string, non-empty)
- `agent_id` (string, non-empty)
- `language` (`"en"`, `"hi"`, or `"hinglish"`)
- `turns` (ordered list of turn objects), each containing:
  - `turn_number` (positive strictly increasing integer)
  - `speaker` (`"agent"`, `"customer"`, or `"system"`)
  - `text` (original verbatim utterance text, preserved without stripping)
  - `timestamp` (optional ISO-8601 timestamp or offset string)

## Windows 11 Setup Instructions

CallGuard pins direct dependencies in `pyproject.toml` and locks the complete dependency tree (including transitive packages) in `requirements.lock` (runtime) and `requirements-dev.lock` (runtime + test/dev). Policy catalogues and the six dashboard synthetic examples are included as package resources in wheels. Their packaged copies are checked against the repository sources by tests.

1. Open PowerShell in the `CallGuard` repository root.
2. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install the locked dependencies and the `callguard` package in editable mode:
   ```powershell
   .\.venv\Scripts\python.exe -m pip install --no-deps -r requirements-dev.lock
   .\.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
   ```

## How to Run the Basic Application

### One-Command Docker Evaluation Demo

From the repository root, with Docker Desktop running and the project Python 3.12 virtual environment installed in editable mode, run this single command in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m callguard.demo
```

The runner builds or updates the local `callguard:demo` image, reuses the `callguard-data` named volume (creating it only if it does not exist), starts the API, and submits the packaged synthetic `en_violation_01.json` transcript to `POST /audits`. It uses a unique demo call ID on each run, so it does not conflict with earlier audits. To make reruns safe, it replaces only containers carrying the runner's `io.callguard.managed-demo=true` label; it never removes or recreates the named volume.

Expected terminal output is a JSON result containing the audit ID, demo call ID, processing status, verdict, redacted evidence, audit URL, and dashboard URL. The bundled sample is designed to produce a violation finding. The API and dashboard remain available in the `callguard-demo` container after the command returns. Actual Docker execution and the three-minute end-to-end time have not been verified in this environment.

Prerequisites: Docker CLI available with its engine running; Python 3.12; project runtime dependencies installed in `.venv`; and the repository's existing editable package setup. This workflow uses only packaged synthetic data and no external application service.

To clean up the demo service while retaining all audit history:

```powershell
docker stop callguard-demo
docker rm callguard-demo
```

Do not remove `callguard-data` if you want to preserve the saved audits. The runner leaves the named volume intact on every run and during cleanup.

## How to Run the Basic Application

Start the FastAPI server from the repository root (`--app-dir src` ensures `callguard` resolves reliably even without an editable install):

```powershell
.\.venv\Scripts\python.exe -m uvicorn callguard.api.app:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

Then open:
- Dashboard UI: `http://127.0.0.1:8000/`
- Health check: `http://127.0.0.1:8000/health`

The dashboard supports transcript submission, result inspection, and browsing saved audit history.

### Dashboard Usage

Start the server with the command above and open `http://127.0.0.1:8000/`.

1. Enter a call ID and paste a transcript JSON document using the format below. You can also load one of the clearly labelled synthetic examples.
2. Select **Run audit**. The dashboard sends the transcript to `POST /audits`, shows a loading state, and prevents another submission until the request finishes.
3. Review the processing status separately from the verdict. An incomplete audit or null verdict is shown as unavailable/incomplete, never as `SAFE`.
4. Evidence quotes use the API's redacted display values. Select an item in Audit History to fetch its current saved details from `GET /audits/{audit_id}`. Use Previous/Next to page through `GET /audits?limit=10&offset=...`.

The dashboard audits completed transcripts only; it does not listen to or transcribe live audio. The sample selector contains fictional synthetic demo data. This dashboard is for project demonstration and does not provide authentication or production access controls.

### HTTP Audit API

`POST /audits` accepts a transcript and optional trusted verification events. It runs synchronously, persists the completed result, and returns `201 Created`; an identical retry returns `200 OK` with `idempotent_replay: true`. It is not a persistent asynchronous queue.

```json
{
  "transcript": {
    "call_id": "CALL-EXAMPLE-001",
    "agent_id": "agent-demo",
    "language": "en",
    "turns": [
      {"turn_number": 1, "speaker": "agent", "text": "I guarantee a 20% return."}
    ]
  }
}
```

The response contains `audit_id`, `processing_status`, `verdict`, policy IDs, detector results, evidence, and timestamps. Sensitive spans are redacted in `verbatim_quote`; the original transcript and evidence remain in SQLite and have no raw-evidence endpoint. Retrieve a result with `GET /audits/{audit_id}` or list history with `GET /audits?limit=20&offset=0`.

The default database file is `data/callguard.sqlite3`. Set `CALLGUARD_DATABASE_PATH` before starting the service to use another local SQLite file.

Run the test suite:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

### Run an In-Process Audit

The rule-based engine is also callable directly from Python:

```python
from callguard.audit import audit_transcript
from callguard.ingest.schema import Transcript

transcript = Transcript.model_validate({
    "call_id": "CALL-EXAMPLE-001",
    "agent_id": "agent-demo",
    "language": "en",
    "turns": [{"turn_number": 1, "speaker": "agent", "text": "I guarantee a 20% return."}],
})
decision = audit_transcript(transcript)
print(decision.processing_status.value, decision.verdict.value)
```

### Makefile & Docker Notes (Platform-Specific)

- **GNU Make on Windows 11:** Windows 11 does not include `make` by default. If you have GNU Make installed (for example via `winget`, Chocolatey, or MSYS2), you can run:
  - `make install` (creates `.venv`, installs `requirements-dev.lock`, and installs `-e .`)
  - `make run` (starts Uvicorn with `--app-dir src`)
  - `make test` (runs `.venv\Scripts\python.exe -m pytest`)
  - `make docker-build` (`docker build -t callguard:phase1 .`)
  - `make docker-run` (creates/reuses the named `callguard-data` volume and runs the container with it mounted)
- **Linux / macOS:** The `Makefile` automatically uses `python3` and `.venv/bin/python` when `OS` is not `Windows_NT`.
- **Docker build context:** `.dockerignore` excludes Git data, local configuration/secrets, virtual environments, caches, tests, benchmarks, and the entire repository `data/` and `policies/` trees. The Dockerfile copies only `pyproject.toml`, `README.md`, `requirements.lock`, and `src/`. Required policy/facts YAML and dashboard examples are packaged under `src/callguard/resources/`; the 60 labelled evaluation cases are not runtime inputs and are not copied into the image.
- **Persistent Docker database:** SQLite is configured at `/var/lib/callguard/callguard.sqlite3` in the image. The store creates missing parent directories on first use. Create a named volume and start the service:
  ```powershell
  docker build -t callguard:phase1 .
  docker volume create callguard-data
  docker run -d --name callguard -p 8000:8000 --mount source=callguard-data,target=/var/lib/callguard callguard:phase1
  ```
  To recreate the container and retain audit history, stop/remove it and start another container with the same named volume:
  ```powershell
  docker stop callguard
  docker rm callguard
  docker run -d --name callguard -p 8000:8000 --mount source=callguard-data,target=/var/lib/callguard callguard:phase1
  ```
  To verify persistence, submit a synthetic audit before removing the first container and retrieve its ID after starting the replacement:
  ```powershell
  $payload = @{ transcript = @{ call_id = "DOCKER-VOLUME-SMOKE-001"; agent_id = "demo"; language = "en"; turns = @(@{ turn_number = 1; speaker = "agent"; text = "Returns depend on market conditions and you may lose money." }) } } | ConvertTo-Json -Depth 6
  $audit = Invoke-RestMethod -Uri http://127.0.0.1:8000/audits -Method Post -ContentType "application/json" -Body $payload
  $auditId = $audit.audit_id
  # After stopping/removing the first container and starting its replacement:
  Invoke-RestMethod -Uri "http://127.0.0.1:8000/audits/$auditId"
  ```
  Docker named-volume persistence is not claimed as verified until this workflow is exercised with Docker. Removing the named volume (`docker volume rm callguard-data`) deletes its stored database.

## Current Limitations

- **Pattern-based detection only:** Rules cover explicit configured wording and known SmartLoan numeric facts. Paraphrases and nuanced negation may be missed or require review.
- **Synchronous processing:** Each POST waits for detector execution and SQLite persistence. There is no persistent job queue, restart recovery, queue admission control, or bounded dedicated worker pool.
- **Single-process SQLite deployment:** SQLite serializes writes and protects duplicate submissions atomically. No multi-host database or production concurrency capacity is claimed.
- **Pattern-based privacy:** API evidence uses configured redaction patterns. The SQLite database is not encrypted and has no authentication or access-control layer; protect the database file accordingly.
- **Synthetic data only:** Transcripts and approved facts are fictional fixtures.
- **No production security claims:** Authentication, authorization controls, rate limiting, encrypted storage, and production-ready log redaction are not claimed.
