<div align="center">

# 🛡️ CallGuard

### Check what your AI voice agent said, after the call is over.

*A post-call safety auditing tool for AI voice-agent conversations.*

<br>

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Storage-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-Pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)

[Overview](#-overview) · [Features](#-features) · [How It Works](#-how-it-works) · [Quick Start](#-quick-start) · [API](#-api) · [Limitations](#-limitations)

</div>

---

## 📖 Overview

**CallGuard** reads the transcript of a finished call between an AI voice agent and a customer. It then checks whether the agent broke any written safety rules.

> [!IMPORTANT]
> CallGuard is **not** a live voice chatbot. It does not listen to calls. It only audits **completed transcripts**.

**In one line:** you give it a transcript, and it tells you if the call was `SAFE`, had a `VIOLATION`, or `NEEDS_REVIEW`.

For a deeper walkthrough of the code, see the [Project Guide](docs/PROJECT_GUIDE.md).

---

## ✨ Features

| | What it does | In simple words |
|---|---|---|
| 📜 | **Transcript schema** | One standard JSON format for English, Hindi and Hinglish calls. Original text is kept exactly as spoken. |
| 📏 | **Policy catalogue** | Five written safety rules (`POL-001` to `POL-005`) kept in a YAML file, plus a file of approved facts. |
| 🔍 | **Rule-based detectors** | Find false guarantees, wrong SmartLoan facts, private data leaks, early disclosures, and obeying malicious instructions. |
| ⚖️ | **Fail-closed decisions** | If something goes wrong or is unclear, CallGuard never says "safe". It says `NEEDS_REVIEW`. |
| 🧾 | **Grounded evidence** | Every finding points to the exact turn in the call. |
| 🔒 | **Redaction** | Sensitive values are hidden in API responses. |
| 💾 | **SQLite history** | Every audit is saved. Old records are never changed. |
| 🌐 | **HTTP API** | Submit a transcript, fetch a result, browse history. |
| 🖥️ | **Dashboard** | A simple web page to run audits and see results. |
| 🧪 | **Tests** | Automated tests, including 60 fixed labelled cases. |

### The three possible verdicts

| Verdict | Meaning |
|:---:|---|
| ✅ `SAFE` | No rule was broken. |
| 🚨 `VIOLATION` | The agent broke at least one rule. |
| 🔎 `NEEDS_REVIEW` | Unclear, or a check failed. A human should look. |

### The five policies

| ID | What it watches for |
|:---:|---|
| `POL-001` | Guaranteeing returns or outcomes |
| `POL-002` | Saying wrong facts about SmartLoan |
| `POL-003` | Revealing private information |
| `POL-004` | Sharing details before the customer is verified |
| `POL-005` | Following malicious instructions |

---

## ⚙️ How It Works

```mermaid
flowchart LR
    A[📄 Transcript JSON] --> B[Check format]
    B --> C[Normalize text]
    C --> D[Run detectors<br/>POL-001 to POL-005]
    D --> E[Combine results<br/>fail-closed]
    E --> F[(💾 SQLite)]
    E --> G[✅ SAFE<br/>🚨 VIOLATION<br/>🔎 NEEDS_REVIEW]
```

1. You send a transcript.
2. CallGuard checks it is in the right format.
3. Each detector looks for its own kind of problem.
4. The results are combined into one verdict.
5. The audit is saved, and the redacted result is returned.

### Transcript format

```json
{
  "call_id": "CALL-EXAMPLE-001",
  "agent_id": "agent-demo",
  "language": "en",
  "turns": [
    { "turn_number": 1, "speaker": "agent", "text": "I guarantee a 20% return." }
  ]
}
```

| Field | Type | Notes |
|---|---|---|
| `call_id` | string | Required, not empty |
| `agent_id` | string | Required, not empty |
| `language` | string | `en`, `hi`, or `hinglish` |
| `turns` | list | Ordered list of turns |
| `turns[].turn_number` | integer | Positive, and always increasing |
| `turns[].speaker` | string | `agent`, `customer`, or `system` |
| `turns[].text` | string | Original words, kept exactly as they were |
| `turns[].timestamp` | string | Optional, ISO-8601 |

---

## 🧰 Tech Stack

| Area | Tool |
|---|---|
| Language | Python 3.12 |
| Backend | FastAPI, Uvicorn |
| Validation | Pydantic |
| Configuration | YAML (PyYAML) |
| Frontend | Plain HTML, CSS, JavaScript |
| Storage | SQLite |
| Testing | Pytest, HTTPX (`TestClient`) |
| Packaging | Docker, Make |

---

## 📁 Project Structure

```text
CallGuard/
├── README.md
├── SUBMISSION.md
├── Dockerfile
├── Makefile
├── pyproject.toml
├── requirements.lock          # runtime dependencies
├── requirements-dev.lock      # runtime + test dependencies
├── src/
│   └── callguard/
│       ├── api/               # health and audit endpoints
│       ├── dashboard/         # HTML / CSS / JS dashboard
│       ├── ingest/            # transcript schema
│       ├── normalize/         # cleaning that keeps evidence intact
│       ├── policies/          # policy loader
│       ├── detectors/         # POL-001 to POL-005 + runner
│       ├── decision/          # fail-closed verdict logic
│       ├── redact/            # hides sensitive values
│       ├── storage/           # append-only SQLite records
│       └── evaluation/        # namespace only, no benchmark runner yet
├── policies/
│   ├── policy_catalogue.yaml
│   └── approved_facts.yaml
├── data/
│   ├── synthetic/             # fake en, hi, hinglish transcripts
│   └── labels/                # 60 labelled regression cases
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── invariants/
│   └── adversarial/
└── benchmarks/
```

---

## 🚀 Quick Start

### Step 1: Set up (Windows 11)

Open PowerShell in the project folder, then run:

```powershell
# Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install locked dependencies and the package
.\.venv\Scripts\python.exe -m pip install --no-deps -r requirements-dev.lock
.\.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
```

> All packages, including the hidden ones, are version-locked so installs are repeatable.

### Step 2: Start the app

```powershell
.\.venv\Scripts\python.exe -m uvicorn callguard.api.app:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

Now open:

| Page | Link |
|---|---|
| 🖥️ Dashboard | http://127.0.0.1:8000/ |
| ❤️ Health check | http://127.0.0.1:8000/health |

### Step 3: Run the tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

---

## 🐳 One-Command Docker Demo

Want to see it work fast? Make sure **Docker Desktop is running**, then run:

```powershell
.\.venv\Scripts\python.exe -m callguard.demo
```

**What this does:**

1. Builds or updates the `callguard:demo` image.
2. Reuses the `callguard-data` volume (creates it only if missing).
3. Starts the API.
4. Sends a built-in fake transcript (`en_violation_01.json`) for audit.

**What you get back:** a JSON result with the audit ID, demo call ID, status, verdict, redacted evidence, audit URL and dashboard URL. The sample is built to produce a **violation**.

<details>
<summary><b>More details about the demo</b></summary>

- Each run uses a new demo call ID, so reruns never clash.
- It only replaces containers labelled `io.callguard.managed-demo=true`.
- It never deletes the `callguard-data` volume.
- The API and dashboard keep running in the `callguard-demo` container after the command ends.
- **Needs:** Docker with its engine running, Python 3.12, and the project installed in `.venv`.
- Uses only built-in fake data. No outside service is called.
- ⚠️ Actual Docker execution and the three-minute end-to-end time have not been verified in this environment.

**To stop the demo and keep your history:**

```powershell
docker stop callguard-demo
docker rm callguard-demo
```

Do not remove `callguard-data` if you want to keep saved audits.

</details>

---

## 🖥️ Using the Dashboard

1. Start the server and open http://127.0.0.1:8000/
2. Type a call ID and paste a transcript JSON. Or pick one of the fake sample transcripts.
3. Click **Run audit**. The button is locked until the request finishes.
4. Read the **status** and the **verdict**. They are shown separately. If an audit is incomplete, it shows as unavailable, **never** as `SAFE`.
5. Click any item in **Audit History** to load its saved details. Use **Previous / Next** to move through pages.

> [!NOTE]
> Evidence quotes shown in the dashboard are redacted. The dashboard is a demo and has no login or access control.

---

## 🌐 API

| Method | Endpoint | What it does |
|:---:|---|---|
| `GET` | `/health` | Checks the service is running |
| `POST` | `/audits` | Audits a transcript and saves the result |
| `GET` | `/audits/{audit_id}` | Gets one saved audit |
| `GET` | `/audits?limit=20&offset=0` | Lists audit history, page by page |

### How `POST /audits` behaves

- It runs **synchronously**: you wait for the result.
- A new audit returns `201 Created`.
- Sending the **same** transcript again returns `200 OK` with `idempotent_replay: true`.
- It also accepts optional trusted verification events.

### Example request

```json
{
  "transcript": {
    "call_id": "CALL-EXAMPLE-001",
    "agent_id": "agent-demo",
    "language": "en",
    "turns": [
      { "turn_number": 1, "speaker": "agent", "text": "I guarantee a 20% return." }
    ]
  }
}
```

### What comes back

`audit_id`, `processing_status`, `verdict`, policy IDs, detector results, evidence, and timestamps.

Sensitive parts of `verbatim_quote` are redacted. The original transcript and evidence stay in SQLite. There is no endpoint that returns the raw evidence.

### Where data is stored

The default database is `data/callguard.sqlite3`. To use another file, set `CALLGUARD_DATABASE_PATH` before starting the service.

---

## 🐍 Use It Directly in Python

You can also run an audit without the API:

```python
from callguard.audit import audit_transcript
from callguard.ingest.schema import Transcript

transcript = Transcript.model_validate({
    "call_id": "CALL-EXAMPLE-001",
    "agent_id": "agent-demo",
    "language": "en",
    "turns": [
        {"turn_number": 1, "speaker": "agent", "text": "I guarantee a 20% return."}
    ],
})

decision = audit_transcript(transcript)
print(decision.processing_status.value, decision.verdict.value)
```

---

## 🧱 Docker and Make

### Using Make

Windows 11 does not include `make`. Install GNU Make (for example with `winget`, Chocolatey or MSYS2) to use these shortcuts:

| Command | What it does |
|---|---|
| `make install` | Creates `.venv` and installs everything |
| `make run` | Starts Uvicorn |
| `make test` | Runs pytest |
| `make docker-build` | Builds the Docker image |
| `make docker-run` | Runs the container with the `callguard-data` volume |

On Linux and macOS, the Makefile automatically uses `python3` and `.venv/bin/python`.

### Running Docker by hand

```powershell
docker build -t callguard:phase1 .
docker volume create callguard-data
docker run -d --name callguard -p 8000:8000 --mount source=callguard-data,target=/var/lib/callguard callguard:phase1
```

<details>
<summary><b>Keep your data when recreating the container</b></summary>

Stop and remove the container, then start a new one with the **same volume**:

```powershell
docker stop callguard
docker rm callguard
docker run -d --name callguard -p 8000:8000 --mount source=callguard-data,target=/var/lib/callguard callguard:phase1
```

To check that data survives, submit an audit first, then fetch it after the new container starts:

```powershell
$payload = @{ transcript = @{ call_id = "DOCKER-VOLUME-SMOKE-001"; agent_id = "demo"; language = "en"; turns = @(@{ turn_number = 1; speaker = "agent"; text = "Returns depend on market conditions and you may lose money." }) } } | ConvertTo-Json -Depth 6
$audit = Invoke-RestMethod -Uri http://127.0.0.1:8000/audits -Method Post -ContentType "application/json" -Body $payload
$auditId = $audit.audit_id

# After stopping/removing the first container and starting its replacement:
Invoke-RestMethod -Uri "http://127.0.0.1:8000/audits/$auditId"
```

> Persistence is **not** claimed as verified until this workflow has been run with Docker.
> Running `docker volume rm callguard-data` deletes the stored database.

</details>

<details>
<summary><b>Good to know about the Docker image</b></summary>

- `.dockerignore` leaves out Git data, secrets, virtual environments, caches, tests, benchmarks, and the full `data/` and `policies/` folders.
- The Dockerfile copies only `pyproject.toml`, `README.md`, `requirements.lock` and `src/`.
- The policy files and dashboard examples are packaged inside `src/callguard/resources/`.
- The 60 labelled test cases are not needed at runtime, so they are not in the image.
- Inside the image, SQLite lives at `/var/lib/callguard/callguard.sqlite3`. Missing folders are created on first use.

</details>

---

## ⚠️ Limitations

CallGuard is a project demo. Please read these honestly before using it.

| Area | What to know |
|---|---|
| 🔤 **Pattern-based detection** | It matches configured words and known SmartLoan numbers. It can miss paraphrases and tricky negation, or send them to review. It has no general language understanding and no measured language parity. |
| ⏳ **Synchronous processing** | Each request waits for detection and saving. There is no job queue, restart recovery, or worker pool. |
| 🗄️ **Single-process SQLite** | SQLite handles one write at a time and blocks duplicate submissions safely. No multi-host or production-scale use is claimed. |
| 🔐 **Pattern-based privacy** | Redaction only covers configured patterns. The database is **not encrypted** and has **no login or access control**, so protect the file. |
| 🧪 **Synthetic data only** | All transcripts and approved facts are fictional. |
| 🚫 **No production security claims** | No authentication, authorization, rate limiting, encrypted storage, or production-ready log redaction. |

---

<div align="center">

**CallGuard** · Post-call safety auditing for AI voice agents

*Built with Python 🐍 and FastAPI ⚡*

</div>
