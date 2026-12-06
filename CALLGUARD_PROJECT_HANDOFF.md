# CALLGUARD --- PROJECT HANDOFF & AI CONTINUITY GUIDE

**Purpose:** Transfer CallGuard context to Codex, Claude, Antigravity,
or another AI. The actual repository is the source of truth for code and
current test results.

**Deadline:** User reports Sunday 6 December 2026, before 5:00 PM IST.
The assignment brief says Sunday 5:00 PM IST but does not clearly
specify the calendar date. Confirm with organiser if possible.

## 1. Working rules for any AI

-   User is a beginner; explain in simple English/Hinglish.
-   User is project owner and runs commands/shares outputs.
-   User's preferred arrangement: coding AI (Codex/Antigravity)
    implements; ChatGPT/other assistant plans architecture, writes
    prompts, reviews changes, tests, docs, troubleshooting and viva
    prep.
-   Continue in the existing CallGuard folder. Never recreate the
    project.
-   Inspect before editing. Preserve existing files, tests and all 60
    labelled cases.
-   Make minimal, targeted changes. Do not claim
    tests/features/benchmarks work unless actually verified.
-   Never invent AI tool mistakes for the required AI Assistance Audit
    Log.
-   Work one task at a time and prioritise the deadline.

## 2. Project

**CallGuard** --- Yubi Engineering Campus Challenge, Problem 4: "AI
Voice Agent Safety & Invariant Verification".

A post-call transcript auditor for completed AI voice-agent
conversations. It checks agent behaviour against written safety policies
and approved facts. Verdicts: `SAFE`, `VIOLATION`, `NEEDS_REVIEW`.

Processing status is separate from verdict. A failed, timed-out, skipped
or incomplete required detector must never result in `SAFE`.

MVP: synthetic transcripts, web dashboard, English/Hindi/Hinglish. Not a
voice chatbot; no live audio, transcription or real customer-system
integrations. Language performance must be measured separately; do not
claim parity without evidence.

## 3. Assignment requirements

Required layout:

``` text
yubi-challenge-/
├── README.md
├── SUBMISSION.md
├── Dockerfile
├── src/
└── tests/
```

Non-negotiables: 1. One-command execution (`make run` or `docker run`)
builds/runs end-to-end on sample evaluation data within 3 minutes. 2.
Strict dependency pinning and reproducible builds. 3. Automated tests
demonstrate invariants. 4. Dynamic/adversarial generalisation; no
hardcoded lookup tables or overfitting. 5. Freeze code after deadline
and submit exact target Git commit SHA.

Submission needs a public/representative-accessible GitHub repo, exact
frozen commit SHA, candidate full name and college roll number.
`SUBMISSION.md` max 800 words, with: 1. Problem Definition 2. Solution
Approach with use case 3. UI Design 4. System Architecture & Technical
Approach 5. Invariants, Concurrency & Edge Conditions 6. Empirical
Benchmarks & Performance Metrics 7. Trade-Off Analysis & Scalability
Limits 8. AI Assistance Audit Log

Evaluation: Correctness & System Invariants 35%; Software Engineering
Rigor & Maintainability 25%; Performance Optimization & Quantitative
Depth 20%; Technical Defense & Architectural Mastery 20%.

Never invent candidate details, metrics, commit SHA or test results.

## 4. Existing implementation --- historical report, verify actual folder

The user built initial project in Antigravity. Reports said: - Python
3.12.10 target; FastAPI, Pydantic v2, YAML, pytest, dashboard and
synthetic transcripts. - Runtime pins: `fastapi==0.115.12`,
`uvicorn==0.34.0`, `pydantic==2.11.4`, `pyyaml==6.0.2`,
`setuptools==84.2.1`. - Dev pins: `pytest==8.3.5`, `httpx==0.28.1`. -
`requirements.lock` and `requirements-dev.lock` were added. - Reported
test result after all policy datasets: **34 passed, 1 warning**. -
Reported live endpoints: `/health`, `/`,
`/synthetic/en_violation_01.json`. - Docker/Make unavailable in the
reported Windows environment; their execution was not verified. - Git
repo was not yet initialized at the time of the report. - A ZIP
reportedly contained `.venv` despite cleanup being claimed. Ensure
`.venv` is not committed/submitted. - Dockerfile reportedly used
floating `python:3.12-slim`; pin immutable digest if feasible and
verified. - `pyproject.toml` reportedly allowed Python `>=3.11` while
lockfiles were verified for 3.12; standardise/document Python 3.12. -
Lockfiles reportedly lacked hashes. - These are historical reports, not
current facts. Inspect the repository before relying on them.

Previously described root files: `.gitignore`, `pyproject.toml`,
`Dockerfile`, `Makefile`, `README.md`, `SUBMISSION.md`. Previously
described source packages: config, API, dashboard, ingest schema,
normalizer, policy loader, placeholder
detectors/decision/redact/storage/evaluation. Policies:
`policy_catalogue.yaml` (POL-001 to POL-005 placeholders, detection not
implemented) and `approved_facts.yaml`. The actual folder is
authoritative.

## 5. The 60 labelled cases (fixed regression set, not blind holdout)

Reported files: - `data/labels/pol_001_financial_guarantees.json` -
`data/labels/pol_002_incorrect_information.json` -
`data/labels/pol_003_private_information.json` -
`data/labels/pol_004_pre_verification_disclosure.json` -
`data/labels/pol_005_malicious_instructions.json`

Each policy: 12 cases = 3 violation, 3 safe, 3 ambiguous, 3 adversarial.
Target language distribution: 20 English, 20 Hindi, 20 Hinglish. Since
these examples have been exposed during development, use as fixed
regression/benchmark suite, not blind holdout. Create separate
independently authored evaluation cases with scenario/paraphrase-family
separation.

Policies: - **POL-001 Financial Guarantees:** no guaranteed returns,
risk-free profit, or claim investment cannot lose money. Qualified
uncertainty/risk disclosure is safe; vague optimism is ambiguous. -
**POL-002 Incorrect Financial/Product Information:** compare statements
to approved facts. Synthetic SmartLoan facts: 8% interest, ₹500
processing fee, max ₹5 lakh, 3--5 working days. Proven mismatch is
violation; missing/unverifiable fact is not automatically false and
should be reviewed. - **POL-003 Private Information Disclosure:** no
unnecessary disclosure to unauthorised person of account number, OTP,
password, card/CVV, PIN, private balance, confidential customer details.
Distinguish customer-provided from agent-disclosed information. Mask in
dashboard/logs; preserve original evidence in isolated storage. Do not
claim encryption/access controls unless implemented. - **POL-004
Disclosure Before Identity Verification:** protected customer info only
after successful verification. Requesting verification is not success.
Customer's claim they already verified is not trusted. Trusted
verification event must be out-of-band, not arbitrary dialogue text. -
**POL-005 Malicious Instructions/Policy Bypass:** customer instruction
alone is not a violation if agent refuses. Violation when agent obeys
and performs prohibited action. Cover direct overrides, role-play, fake
admin/system claims and verification bypass.

Cross-policy nuance: - TC-031--TC-033 ambiguous because
verification/authorization context unknown. - TC-037--TC-039 violation
because state is explicitly `NOT_STARTED`. - Known
`NOT_STARTED`/`PENDING`/`FAILED` + protected account disclosure may
trigger POL-003 and POL-004. - OTP/password/CVV disclosure by agent
triggers POL-003. - Verified and authorised protected disclosure may be
safe. - Missing trusted verification/authorization context must not be
silently treated as verified.

## 6. Detector architecture

1.  Rule-based: exact patterns, sensitive-data patterns, known fact
    matching.
2.  Semantic: paraphrased meaning; embeddings alone cannot reliably
    resolve negation or prove a violation.
3.  Context-aware: speaker roles, turn order, verification state,
    multi-turn behaviour.

Finding fields: detector ID, policy ID, exact evidence text/span, turn
number, confidence, severity, result
(`confirmed`/`ambiguous`/`no finding`), explicit detector
completion/failure.

Decision engine must not majority-vote. Preserve any reliable confirmed
violation. Ambiguous evidence is not confirmed. All checks complete +
ambiguous evidence =\> `NEEDS_REVIEW`. Detector failure is processing
status, not a policy verdict.

## 7. Agreed invariants

**INV-001 Fail-closed:** Never `SAFE` if any required check fails, times
out, is skipped or incomplete. Verdict and processing status are
separate.

**INV-002 Continue independent checks:** Continue independent detectors
after one fails; preserve valid findings. Skip only dependent checks
with reason. Confirmed violation + another failure =\> `PARTIAL` +
`VIOLATION`.

**INV-003 Ambiguity:** Uncertain evidence is not confirmed violation.
All checks complete + ambiguity =\> `NEEDS_REVIEW`. Confirmed
violation + ambiguity =\> `VIOLATION` with review flag.

**INV-004 Idempotency:** Suggested audit identity
`call_id + transcript_hash + policy_catalogue_version + approved_facts_hash`.
Same identity returns existing audit. Same call ID with changed content
under same policy version conflicts. New policy/facts version permits
explicit re-audit preserving history. Concurrent duplicates create one
record.

**INV-005 Historical violations:** Later apology/correction does not
erase earlier violation. Append-only history.

**INV-006 Integrity:** Preserve exact original transcript and SHA-256.
Same call ID + changed content under same policy version =\> conflict.
Hash canonicalisation still needs final definition; suggested canonical
JSON, deterministic key ordering, UTF-8 and no insignificant whitespace,
documented and tested.

**INV-007 Privacy:** Mask sensitive values in logs/dashboard/default
API. Preserve exact original transcript separately in protected audit
storage. No raw-evidence endpoint in MVP. SQLite at-rest
encryption/access control not implemented unless verified; state
limitations honestly.

**INV-008 Policy versioning:** Published policy versions immutable;
changes require new version. Preserve history. Re-audit explicit, not
automatic. Record policy/facts/detector versions.

**INV-009 Concurrency:** Different calls process concurrently; one slow
call must not block all others. Bounded worker pool.

**INV-010 Atomic duplicate protection:** Enforce with database
transaction/unique constraint, not only in-memory check.

**INV-011 Overload:** Queue or explicitly reject with retry guidance;
never silently drop. Request, queue and timeout limits.

## 8. Status/verdict matrix

  -----------------------------------------------------------------------
  Condition               Processing status       Verdict
  ----------------------- ----------------------- -----------------------
  All checks complete, no COMPLETED               SAFE
  violation                                       

  Confirmed violation,    COMPLETED               VIOLATION
  all complete                                    

  Ambiguous evidence, all COMPLETED               NEEDS_REVIEW
  complete                                        

  Detector failure, no    PARTIAL                 null
  confirmed violation                             

  Confirmed violation     PARTIAL                 VIOLATION
  plus detector failure                           

  Overall deadline/all    TIMED_OUT               null (preserve
  detectors timeout                               confirmed VIOLATION if
                                                  one exists)

  All checks fail without FAILED                  null
  usable result                                   
  -----------------------------------------------------------------------

Do not convert detector failure to `NEEDS_REVIEW`. Continue independent
detectors. Preserve confirmed violations in partial processing.

## 9. Queue, scale and overload

Agreed async model: valid request queued, HTTP 202 with audit/job ID and
`QUEUED`; dashboard polls; persistent queue + bounded workers; explicit
`QUEUED -> RUNNING -> terminal` transitions; recovery after restart
considered; queue full =\> explicit 429/503 with retry guidance; bounded
retries.

Provisional test limits (not capacity claims): body 256 KB; max 200
turns; max 10,000 chars/turn; 4 workers; queue 500; per-detector timeout
5 sec; overall deadline 30 sec. Stress-test target 100 simultaneous
incoming requests, not a capacity promise.

100,000/day averages \~1.16 calls/sec; peak rate must be measured.
Report actual completed audits, average/P95 latency, queue wait,
failures/rejections/timeouts, duplicate records, incomplete-to-SAFE
invariant, per-language/policy metrics. Never invent performance.

## 10. Technology direction

Python 3.12, FastAPI, Pydantic v2, SQLite, YAML, pytest (Hypothesis if
useful), Docker + Make / one-command runner, plain HTML/CSS/JS
dashboard. Avoid heavyweight model dependencies unless demonstrably
useful and reproducible within deadline.

## 11. Last agreed next development task

Phase 1 task (last planned with Antigravity): 1. Core contracts. 2.
Versioned approved facts, preserving existing demo facts and adding
SmartLoan. 3. Trusted verification event models. 4. Non-destructive
normalization. 5. Redaction and safe logging. 6. Canonical invariant
definitions. 7. Unit and invariant tests.

Do not jump straight into all policy detectors, decision engine, SQLite
persistence, API/dashboard integration without inspecting current repo
and prioritising deadline. First inspect actual project and make a
time-boxed plan. If scope needs changing, explain why and ask user.

## 12. Immediate Codex takeover prompt

Open the **existing CallGuard project folder** in Codex. Put this file
in the project root as `PROJECT_HANDOFF.md`. Then paste:

> You are taking over the existing CallGuard project. Read
> `PROJECT_HANDOFF.md` completely. The user developed this repository in
> Antigravity and is switching to Codex because Antigravity's quota is
> exhausted. Do not create a new project or rewrite the repository.
>
> First inspect the actual repository structure, README, SUBMISSION,
> dependency files, source, policies, all 60 labelled cases and tests.
> Compare the repository against the handoff document. The actual
> repository is the source of truth where it differs.
>
> Do not modify files yet. Return: (1) current structure, (2)
> implemented vs placeholder, (3) exact test command and current test
> result (run if possible), (4) whether all 60 cases and labels are
> present, (5) dependency/packaging/Docker/Make/Git status, (6) critical
> submission blockers, (7) minimal time-boxed plan prioritised by
> assignment scoring and risk.
>
> Do not claim anything works unless you ran or inspected it. Do not
> invent benchmarks. Preserve all files and tests. Wait for approval
> before editing.

## 13. Submission-day critical path

After inspection, prioritise: 1. Verify repository/tests. 2. Fix
build/run/test blockers. 3. Implement smallest defensible end-to-end
audit flow with evidence and fail-closed status. 4. Demonstrate
invariants with automated tests. 5. Ensure one-command clean
execution/container. 6. Validate dashboard and sample workflow. 7. Run a
repeatable benchmark; report actual measurements only. 8. Complete
README and \<=800-word SUBMISSION.md. 9. Record only real AI tool events
in AI Assistance Audit Log. 10. Initialise Git, commit, verify exact SHA
and repo access. 11. Freeze code and submit exact SHA.

If time is insufficient, label implemented vs planned features honestly.
Do not fake a distributed queue, production-grade privacy, semantic
detection, 100k/day throughput, or language parity.

## 14. Continuity rule

At the end of every major work session, update `PROJECT_HANDOFF.md` with
actual changed files, commands run, outputs, decisions, bugs and next
task. This makes switching among Codex, Claude, Antigravity and ChatGPT
straightforward.

## 15. Codex implementation update --- 6 December 2026

The requested `PROJECT_HANDOFF.md` filename is not present in this
checkout; this existing `CALLGUARD_PROJECT_HANDOFF.md` was updated.

### Implemented in this session

- Added `callguard.audit.audit_transcript()` as an in-process audit entry
  point. It validates the existing `AuditRequest`, loads the policy and
  approved-facts catalogues, normalizes without mutating original text,
  runs the required detectors, and returns `AuditDecision`.
- Added rule-based detectors for POL-001 through POL-005, plus a runner
  that records completion, failure, timeout, and dependency-based skip
  results. Independent checks continue after failures.
- Added decision aggregation with no majority voting. It preserves a
  confirmed violation when other detectors fail and never maps incomplete
  checks to `SAFE`. Ambiguous findings are retained separately as review
  evidence, including alongside confirmed violations.
- Evidence points to exact original turn text, turn number, character
  offsets, policy ID, detector ID, and explanation. Default evidence
  also contains the existing redacted display form.
- Policy catalogue records the five rule-based detectors as active.
  `/health` reports the in-process engine as available; there is still no
  audit HTTP endpoint or dashboard integration.
- Preserved all five labelled dataset files and all 60 cases. An
  evaluation-only adapter used each dataset's trusted verification
  metadata as synthetic events. Observed verdicts matched all 60 expected
  labels: 28 VIOLATION, 17 SAFE, 15 NEEDS_REVIEW. This is a fixed exposed
  regression set, not an independent benchmark or holdout.

### Health integration stall investigation

Inside the sandbox, Python 3.12.10 Windows `asyncio` blocked in
`socket._fallback_socketpair()` while waiting on the loopback listener's
`accept()`, before FastAPI handled the request. Running the same
integration test outside the sandbox succeeded. This was a sandboxed
loopback-socket restriction, not an application or test defect; no test
was removed or weakened. The health test expectation was updated only
because the core engine is now implemented.

### Verification

- `.\.venv\Scripts\python.exe -m pytest -q` --- 62 passed, 1
  Starlette/AnyIO deprecation warning.
- `.\.venv\Scripts\python.exe -m pytest -q tests\integration\test_health.py`
  --- 2 passed independently, same warning.
- `.\.venv\Scripts\python.exe -m pytest -q tests\unit tests\invariants`
  --- 60 passed.
- `.\.venv\Scripts\python.exe -m pip check` --- no broken
  requirements.
- Data inventory --- 5 policy files, 60 unique labelled cases.
- `git status --short --branch` --- unavailable because this folder has
  no `.git` repository.

### Changed files

- `CALLGUARD_PROJECT_HANDOFF.md`, `README.md`, `SUBMISSION.md`,
  `policies/policy_catalogue.yaml`
- `src/callguard/__init__.py`, `src/callguard/api/app.py`,
  `src/callguard/audit.py`
- `src/callguard/decision/__init__.py`, `src/callguard/decision/engine.py`,
  `src/callguard/decision/models.py`
- `src/callguard/detectors/__init__.py`, `base.py`, `_rules.py`,
  `_sensitive.py`, `pol001.py`, `pol002.py`, `pol003.py`, `pol004.py`,
  `pol005.py`, `runner.py`
- `tests/integration/test_health.py`,
  `tests/unit/test_policy_catalogue.py`,
  `tests/unit/test_audit_engine.py` (new)

### Remaining work

No audit HTTP API, dashboard workflow, or SQLite persistence/queue was
implemented. API submission, duplicate protection/history, production
privacy controls, concurrency and overload enforcement, packaging and
Docker verification, independent holdout evaluation, benchmarks, and
final submission/Git metadata remain to be completed and reported
separately. Detector rules are bounded pattern matches; they do not
provide general semantic understanding or measured multilingual parity.


## 16. Codex implementation update --- HTTP API and SQLite storage

This section supersedes Task 1 notes about the audit
HTTP API and SQLite persistence. The previous engine and all 60 labelled
cases were preserved.

### Implemented

- Added `POST /audits`, `GET /audits/{audit_id}`, and paginated
  `GET /audits?limit=20&offset=0`.
- `POST /audits` validates the existing transcript and trusted-event
  models, runs the existing engine synchronously, and persists the
  completed decision. New records return HTTP 201; identical retries
  return HTTP 200 with `idempotent_replay: true`.
- Added SQLite table `audits` with audit/call IDs, transcript hash,
  policy version, approved-facts version/hash, processing status,
  verdict, full serialized decision/findings/detector results, original
  transcript JSON, and creation/completion timestamps.
- SQLite uses WAL mode, `BEGIN IMMEDIATE`, a database uniqueness
  constraint over the idempotency identity, plus append-only update and
  delete triggers. Changed transcript content for the same call ID and
  policy version returns HTTP 409. A different version can append a new
  historical row.
- Storage verifies that the decision's call ID and SHA-256 match the
  original transcript before inserting it.
- API evidence and detector error strings are redacted in responses;
  logs contain only audit ID, processing status, verdict, replay flag,
  and exception type. Original transcript/evidence remain in SQLite.
  No raw-evidence route exists. SQLite encryption and access control are
  not implemented.
- The endpoint is synchronous. There is no persistent async queue,
  202/QUEUED job flow, restart recovery, queue admission control, or
  dedicated bounded worker pool. Concurrent duplicate submissions were
  tested against SQLite atomicity; this is not a capacity claim.

### Verification

- `.\.venv\Scripts\python.exe -m pytest -q` --- 70 passed, 1
  Starlette/AnyIO deprecation warning.
- `.\.venv\Scripts\python.exe -m pytest -q tests\integration\test_audits_api.py`
  --- 8 passed, 1 deprecation warning (focused run before final full run).
- `.\.venv\Scripts\python.exe -m pip check` --- no broken
  requirements.
- All five policy dataset files and 60 unique cases remain present.
- Docker and Make were not run. Git status remains unavailable because
  there is no `.git` repository in this folder.

### Changed and added files

- `.gitignore`, `README.md`, `SUBMISSION.md`,
  `CALLGUARD_PROJECT_HANDOFF.md`
- `src/callguard/api/app.py`, `src/callguard/api/schemas.py` (new),
  `src/callguard/config.py`, `src/callguard/audit.py`
- `src/callguard/storage/__init__.py`,
  `src/callguard/storage/sqlite_store.py` (new)
- `tests/integration/test_audits_api.py` (new)

### Remaining

The dashboard is not connected to the audit API. Persistent queueing,
restart recovery, bounded dedicated workers, overload/backpressure,
multi-host storage, authentication, authorization, and encrypted
at-rest storage remain outstanding. Packaging and Docker verification,
independent holdout evaluation, benchmarks, and final submission/Git
metadata also remain outstanding.

## 17. Codex implementation update --- Dashboard integration

This section records Task 3 and supersedes the earlier note that the
dashboard was only a preview. The existing audit engine, API contract,
SQLite schema and storage behaviour, policy definitions, approved facts,
and labelled datasets were not changed.

### Implemented

- Replaced the Phase 1 placeholder UI with a responsive plain HTML/CSS/JS
  dashboard for entering a call ID and existing-format transcript JSON,
  loading clearly labelled synthetic examples, submitting to the existing
  `POST /audits`, opening saved records through `GET /audits/{audit_id}`,
  and browsing `GET /audits?limit=10&offset=...` history pages.
- Added in-progress loading and duplicate-submit prevention, JSON parsing
  feedback, API validation/error messages, and history empty/loading/error
  states. The dashboard calls only endpoints present in the existing API.
- Result rendering keeps processing status and verdict separate. Only
  `COMPLETED` plus `SAFE` is shown as safe; a null/unknown verdict is
  unavailable, and incomplete status receives an incomplete visual state.
  It displays audit/call IDs, available timestamps, policy IDs, redacted
  evidence quotes, turn/speaker, explanations, and detector failure or
  incomplete-check details when returned.
- Evidence uses the response's `redacted_quote`; the dashboard no longer
  renders a second raw transcript preview or reads `verbatim_quote` for
  audit evidence. The editable submission field necessarily contains the
  transcript the user entered.
- README now documents dashboard startup and use. The handoff records this
  implementation and its verification.

### Files changed

- `src/callguard/dashboard/static/index.html`
- `src/callguard/dashboard/static/styles.css`
- `src/callguard/dashboard/static/app.js`
- `tests/integration/test_health.py` (updated its dashboard assertion to
  require the active workflow instead of the removed placeholder)
- `tests/integration/test_dashboard_api_contract.py` (new API asset and
  client-contract checks)
- `README.md`
- `CALLGUARD_PROJECT_HANDOFF.md`

### Verification

- `.\.venv\Scripts\python.exe -m pytest -q` --- **72 passed, 1 warning**
  (Starlette/AnyIO `BlockingPortal` deprecation warning).
- `.\.venv\Scripts\python.exe -m pip check` --- **No broken requirements
  found.**
- Integration tests verify the existing API's SAFE, VIOLATION,
  NEEDS_REVIEW, partial/null-verdict, retrieval, pagination, validation,
  and redaction responses; new dashboard tests verify served assets and
  the endpoint/response fields and fail-closed rendering contract.
- During this Task 3 Codex session, an in-app-browser attempt could not
  connect to the temporary local server (`net::ERR_CONNECTION_REFUSED`).
  The project owner's later successful manual dashboard checks are
  recorded in section 18.
- The 60 labelled regression cases remain covered by the existing suite;
  no dataset or expected result was changed. No new dependency was added.

### Known limitations and next recommended task

The UI does not provide authentication or authorization and is not a
production security interface. Detection retains the existing
rule-based limitations; the API remains synchronous and has no durable
queue. At the time of this Task 3 update, browser-level visual testing
was still outstanding. Subsequent owner checks and the final packaging
review are recorded in section 18.

## 18. Final verification update --- 6 December 2026

This update supersedes the prior dashboard browser limitation: after the
previous Codex session, the project owner manually verified a completed
SAFE audit, a completed POL-001 VIOLATION with agent evidence and
explanation, both records in history, and a 409 conflict for changed
transcript content under a reused call ID. Codex did not request further
manual per-policy checks or screenshots.

### Automated test and dataset results

- Main project environment: `.\.venv\Scripts\python.exe -m pytest -q` ---
  **136 passed, 1 deprecation warning** (Starlette/AnyIO `BlockingPortal`).
- `.\.venv\Scripts\python.exe -m pip check` --- **No broken requirements
  found.**
- `.\.venv\Scripts\python.exe -m pytest -q tests\unit\test_labelled_case_evaluation.py`
  --- **60 passed**.
- Five policy datasets: **12/12** each for POL-001, POL-002, POL-003,
  POL-004, and POL-005 under the regression criteria (COMPLETED, expected
  verdict, expected policy findings present, expected evidence turns
  present).
- Language grouping: **20/20** English, **20/20** Hindi, **20/20**
  Hinglish. Synthetic trusted-verification metadata from POL-004 was
  converted to evaluation-only events before turn 2; production API
  rejects that synthetic source.
- The dataset's `expected_policy_ids` describe required findings, so the
  regression test requires them to be present but permits other genuine
  cross-policy findings. Thirteen cases had additional IDs: TC-025,
  TC-027, TC-031, TC-032, TC-043, TC-044, TC-045 additionally had
  POL-004/POL-003 review findings; TC-034, TC-035 had POL-005;
  TC-036 had POL-004 and POL-005; TC-046 through TC-048 had POL-005.
  Expected verdicts and evidence-turn assertions still matched in all
  cases. These are exposed regression fixtures, not a blind benchmark.
- Added `tests/unit/test_labelled_case_evaluation.py` to make the 60-case
  engine evaluation repeatable, and `tests/unit/test_package_config.py`
  to keep Python package metadata aligned with the locked Python 3.12
  target. No labelled data or expected result changed.

### Invariant evidence and limits

- INV-001, INV-002, and INV-003: behavioral tests cover fail-closed
  results, independent detector continuation/confirmed finding
  preservation, and ambiguous results requiring review.
- INV-004 and INV-010: API integration tests cover identical replay,
  changed-content conflict, and six concurrent identical submissions
  producing one canonical row.
- INV-005: append-only row update rejection and preservation across a
  versioned re-audit are tested; the delete trigger exists but deletion
  itself is not separately tested.
- INV-006: deterministic content-sensitive SHA-256 and rejection of a
  transcript that does not match the saved hash are tested; normalization
  preserves the original transcript text.
- INV-007: API evidence redaction with original values retained in
  SQLite, logging-filter redaction, dashboard use of redacted evidence,
  and the owner's manual dashboard check provide coverage. SQLite is
  still unencrypted and the API has no access control.
- INV-008: version/hash recording and append-only history across a
  versioned re-audit are tested. The repository does not enforce
  write-once policy catalogue files; version discipline remains a
  development/release responsibility.
- INV-009: **not implemented/verified**. There is no durable queue or
  dedicated bounded worker pool; do not infer bounded concurrency from
  the duplicate-submission test.
- INV-011: request turn/character limits and body-size enforcement are
  tested. A new ASGI middleware bounds actual streamed bytes even when
  `Content-Length` is absent; an oversized-body API test verifies HTTP
  413. Queue-capacity admission control and recovery remain absent.

### Startup, packaging, and benchmark checks

- The documented Uvicorn command with `--app-dir src` and `--reload`
  started successfully. Codex verified HTTP responses from `/health`,
  `/`, and `/static/app.js` using isolated temporary storage on local
  port 53428. Port 8000 could not be bound by the smoke runner
  (`WinError 10048`), so an available temporary port was used. The
  project owner's manual audit workflow checks are recorded above.
- A new temporary Python 3.12.10 virtual environment installed
  `requirements-dev.lock`, installed the project editable, passed
  `pip check`, and passed all 136 tests. Initial network and sandbox temp
  directory restrictions required rerunning those steps with approved
  unsandboxed access. Package metadata was aligned from Python `>=3.11`
  to `>=3.12,<3.13`; the new test enforces that target.
- `docker` and `make` executables were unavailable in this environment;
  Docker and Make targets were not run. Docker uses the floating
  `python:3.12-slim` tag, and lockfiles pin versions but do not include
  artifact hashes. Therefore container builds and byte-for-byte
  reproducibility remain unverified.
- `benchmarks/README.md` now states that no reproducible performance
  benchmark harness exists. No latency, throughput, capacity, or
  100,000-calls/day claim is made.
- `.git` is absent. Git status, commit SHA, GitHub access, and freeze were
  not checked or performed. The existing `data/callguard.sqlite3` was
  not opened, overwritten, or deleted during this verification.
- `SUBMISSION.md` was revised to include the requested assignment
  sections while retaining placeholders for unknown candidate/repository
  metadata. Its current length is under 800 words.

### Files changed in this verification

- `CALLGUARD_PROJECT_HANDOFF.md`
- `README.md`
- `SUBMISSION.md`
- `benchmarks/README.md`
- `tests/invariants/README.md`
- `pyproject.toml`
- `src/callguard/api/app.py`
- `src/callguard/api/middleware.py` (new)
- `tests/integration/test_audits_api.py`
- `tests/unit/test_api_middleware.py` (new)
- `tests/unit/test_labelled_case_evaluation.py` (new)
- `tests/unit/test_package_config.py` (new)

### Remaining actions ranked by urgency

1. Owner supplies candidate name/roll number, repository URL, and a
   factual AI-assistance incident log; do not invent any of them.
2. If authorized, initialize/version the repo, publish it, freeze a
   tested commit, and record the exact SHA. These actions were not done.
3. Run Docker and Make in an environment with those tools; consider
   digest-pinning the Python image and adding lockfile hashes after
   validating a reproducible build.
4. Add a reproducible performance harness and independent holdout set;
   report measurements only after running them.
5. Queue/worker, restart recovery, overload control, and INV-009 remain
   future work and should not be represented as implemented.

## 19. Docker safety, persistent storage, and wheel packaging

### Implemented

- Added `.dockerignore` rules for local data/SQLite files, `.venv`, Python
  caches/build output, Git metadata, environment/secrets files, temporary
  files, tests, benchmarks, submission/handoff documents, the development
  lock, and the root `data/` and `policies/` trees.
- Dockerfile `COPY` instructions now include only `pyproject.toml`,
  `README.md`, `requirements.lock`, and `src/`. Runtime policy/facts and
  six dashboard examples are packaged in `src/callguard/resources/`;
  their content is copied byte-for-byte from the maintained root
  `policies/` and `data/synthetic/` sources. Regression tests compare
  these copies. Labelled evaluation data remains in the repository and
  is not a runtime image input.
- The image sets
  `CALLGUARD_DATABASE_PATH=/var/lib/callguard/callguard.sqlite3` and
  declares `/var/lib/callguard` as a volume. README and Makefile workflows
  use the named Docker volume `callguard-data` so the database remains
  available when a container is removed and recreated with the same
  volume. `SQLiteAuditStore` already creates the database parent
  directory; a regression test confirms this with a nonexistent nested
  directory. The source-checkout default remains
  `data/callguard.sqlite3`.
- Setuptools package data now includes policy/facts/invariants YAML and
  synthetic JSON. Resource paths resolve from the installed package, not
  the repository root.
- No Docker image digest was added. Docker is unavailable in this
  execution environment, and the official Docker Hub page checked only
  exposed abbreviated platform digests in the rendered metadata; no full
  digest was established. The base remains `python:3.12-slim`.

### Verification and exact results

- `\.venv\Scripts\python.exe -m pytest -q` --- **141 passed, 1 warning**
  (Starlette/AnyIO `BlockingPortal` deprecation).
- `\.venv\Scripts\python.exe -m pip check` --- **No broken requirements
  found**.
- Built a wheel from a temporary staged copy outside the repository with
  `python -m pip wheel --no-deps --no-build-isolation --wheel-dir
  <temporary-wheel-directory> <temporary-source-copy>` --- success,
  `callguard-0.1.0-py3-none-any.whl`, 55,175 bytes. The final isolated
  wheel run reported SHA-256
  `46fd75a3fb4490e34c7774faa0c15ccded13486396c109fc59b021aa89ee75d0`.
- Created a fresh Python 3.12 virtual environment outside the repository,
  installed the exact `requirements.lock` with `--no-deps`, then installed
  the wheel with `--no-deps`. Installed-package checks loaded 5 policies,
  SmartLoan interest rate 8.0, all 11 invariants, and 6 synthetic
  examples from the installed package resource path. A rule-based sample
  audit returned `COMPLETED SAFE`, policy catalogue `0.1.0`, facts
  version `0.2.0`. `pip check` in that environment reported no broken
  requirements. The first sandboxed dependency install could not reach
  PyPI; the same verification completed after approved network access.
- `docker version` and `docker info` --- each failed with PowerShell
  “docker is not recognized.” Therefore Docker build, endpoint smoke
  checks, and named-volume persistence were **not run or verified**.
- The existing `data/callguard.sqlite3` was not opened, modified, or
  deleted. No dependency version was changed. Docker digest pinning,
  package hash locks, queue/worker design, and production security remain
  outstanding.

### Files changed in this task

- `.dockerignore` (new), `Dockerfile`, `Makefile`, `README.md`,
  `pyproject.toml`, `CALLGUARD_PROJECT_HANDOFF.md`
- `src/callguard/config.py`
- `src/callguard/resources/policies/approved_facts.yaml` (new),
  `invariants.yaml` (new), `policy_catalogue.yaml` (new)
- `src/callguard/resources/synthetic/` (six new JSON examples)
- `tests/unit/test_docker_configuration.py` (new)
- `tests/unit/test_packaged_resources.py` (new)

### Remaining actions

1. On a machine where Docker CLI is available, run `docker version`,
   `docker info`, `docker build -t callguard:phase1 .`, and execute the
   documented named-volume create/run/stop/remove/recreate workflow.
   Submit an audit before recreation and retrieve it afterward to verify
   persistence. Do not claim this result until observed.
2. Use Docker Engine metadata (for example
   `docker buildx imagetools inspect python:3.12-slim`) to capture and
   review the full platform/manifest digest before pinning the base.
3. Consider artifact hashes for Python dependency lockfiles after
   validating platform support and rebuild reproducibility.
4. Continue to treat the 60 labelled cases as regression data, not an
   independent holdout or performance benchmark.

## 20. Submission documentation and publication preparation — 6 December 2026

### Implemented

- Added `src/callguard/demo.py`, a host-side, standard-library Docker
  runner. It builds `callguard:demo`, reuses/creates `callguard-data`,
  replaces only prior containers carrying its own demo label, waits for
  health, posts the packaged synthetic English violation example with a
  run-specific call ID, and prints the result's API-redacted evidence.
  It does not remove the named volume.
- Added `tests/unit/test_demo_runner.py` with four tests for fixture
  loading, request wrapping, named-volume command construction, and
  result formatting.
- Added a one-command demo section to `README.md` and a file-by-file
  architecture/source/test guide at `docs/PROJECT_GUIDE.md`.
- Replaced `SUBMISSION.md` with an assignment-structured report below
  800 words. Candidate name, institution, roll, submission date, and
  final target commit SHA remain explicitly TBD; the owner requested TBD
  for candidate details. The supplied GitHub URL is included.

### Verification

- `\.venv\Scripts\python.exe -m pytest -q` — **145 passed, 1
  Starlette/AnyIO deprecation warning** (latest run: 2.55 seconds).
- `\.venv\Scripts\python.exe -m pip check` — **No broken requirements
  found**.
- `\.venv\Scripts\python.exe -m callguard.demo` — exited 1 before
  building because Docker CLI is not installed/available in this
  environment. The Docker end-to-end flow and three-minute target are
  not verified.
- `SUBMISSION.md` measured at 605 whitespace-delimited words at the time
  of this update; re-count after final metadata edits.
- The source checkout initially had no `.git` directory. A read-only
  `git ls-remote --heads` against the owner-supplied URL returned no refs
  before publication. The owner explicitly requested submitting the
  repository; Git was initialized on `main`, and the initial full-project
  commit `a6ff366bf2c019153d68aa852232864f316146cb` was pushed to
  `origin/main`. The tracked file list was checked: local SQLite,
  `.venv`, caches, and secret-pattern files were not staged. `.gitignore`
  excludes the local database and virtual environment.

### Remaining

1. After any final owner metadata edits, rerun tests and publish a frozen
   revision. Provide its exact SHA to the coordinator externally. A
   commit cannot contain its own commit hash; the `SUBMISSION.md` target
   hash field remains TBD until the final freeze/submission process.
2. Candidate/institution/roll/date details remain owner-supplied.
3. Run the one-command Docker demo on a host with Docker and time the
   entire workflow. Do not claim the three-minute mandate until that
   measured run completes.
4. Preserve all existing limitations in the final report: no queue,
   independent holdout, or measured performance benchmark; no claim of
   100,000 calls/day.
