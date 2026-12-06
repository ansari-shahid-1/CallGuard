# Problem 4 — AI Voice Agent Safety & Invariant Verification

**Candidate Name:** TBD — owner to supply  
**Institution & Roll Identifier:** TBD — owner to supply  
**GitHub Repository Link:** https://github.com/ansari-shahid-1/CallGuard  
**Target Commit Hash:** TBD — report the published frozen revision to the coordinator  
**Submission Date:** TBD — owner to confirm

## 1. Problem Definition

CallGuard audits completed voice-agent transcripts for five policy risks. The assignment describes continuous auditing at 100,000 daily calls; this implementation is a synchronous post-call MVP. It does not capture or transcribe live audio and has no measured capacity at that scale.

## 2. Solution Approach with Use Case

An operator submits a completed transcript through the dashboard or HTTP API. FastAPI validates it, runs five rule-based detectors, and stores the result in SQLite. Findings cite policy, detector, turn, evidence span, and explanation. Approved facts are used for product checks; pre-verification checks rely on trusted out-of-band events. The decision engine keeps processing status separate from verdict, fails closed, preserves confirmed findings after other detector failures, and routes ambiguous evidence to review. Rules are auditable and inexpensive; they trade semantic and paraphrase coverage for predictable behavior.

## 3. User Interface Design

The plain HTML/CSS/JavaScript dashboard submits transcript JSON and displays status, verdict, redacted evidence, audit details, and history. It is a demonstration UI without authentication or authorization.

## 4. System Architecture & Technical Approach

Python 3.12, Pydantic, FastAPI, YAML, and SQLite form a modular `src/callguard` application. A request passes schema and size validation, normalization, independent detectors, decision aggregation, redaction, and transactional persistence. SQLite uniqueness and transactions enforce duplicate protection; original evidence is retained in storage while default API evidence is redacted. A Docker demo runner builds the image, reuses a named volume, and submits a packaged synthetic transcript. Its end-to-end Docker execution has not been verified in the current environment.

## 5. Invariants, Concurrency & Edge Conditions

Tests cover incomplete processing never returning SAFE, independent detector continuation, ambiguous findings, transcript hashing, redaction, append-only history, policy/facts versioned re-audits, idempotency, and concurrent identical submissions. The API is synchronous: there is no durable queue, bounded worker pool, restart recovery, or overload admission control. SQLite is unencrypted at rest; authentication and authorization are absent.

## 6. Empirical Benchmarks & Performance Metrics

The fixed development regression set has 60 cases (12 per policy; 20 each in English, Hindi, and Hinglish); the automated suite checks expected verdicts, policy findings, and evidence turns. These cases are not a blind holdout. On Windows, Python 3.12.10, the latest full run passed 145 tests with one Starlette/AnyIO deprecation warning in 2.55 seconds. That is test-suite runtime, not an audit throughput benchmark. No latency percentiles, throughput baseline, independent accuracy evaluation, or 100,000-calls/day capacity has been measured.

## 7. Trade-Off Analysis & Scalability Limits

At 10× request rate, synchronous detector work consumes the API process's request capacity; SQLite serializes writes and can increase lock wait. At 10× history size, listing and storage maintenance need continued query/index review. Proposed remediation is a durable bounded queue with workers, explicit overload responses, and a server database if measured SQLite contention requires it. None is implemented. Dependencies are version-pinned but locks lack artifact hashes; Docker uses floating `python:3.12-slim`.

## 8. AI Assistance Audit Log

Project work used Google Antigravity, Codex, and ChatGPT. ChatGPT initially gave a request example with an outer `transcript` wrapper without distinguishing direct API input from dashboard input. Pasting it into the dashboard caused schema errors. The OpenAPI schema exposed the mismatch: the dashboard expects the Transcript object and adds the API wrapper, while direct API callers send the wrapper. The dashboard input was corrected; the incident is attributed to ChatGPT, not Codex or Antigravity.
