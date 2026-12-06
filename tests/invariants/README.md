# Invariant coverage

`test_invariants_catalogue.py` checks that the agreed invariant identifiers and definitions remain present. Behavioral coverage lives in the unit and API integration suites:

- Fail-closed status/verdict validation, independent detector continuation, and ambiguity handling: `tests/unit/test_audit_engine.py` and `tests/unit/test_core_contracts.py`.
- Idempotency, changed-content conflicts, append-only history, stored transcript integrity, and concurrent duplicate submissions: `tests/integration/test_audits_api.py`.
- Redacted output with original evidence preserved in storage: `tests/unit/test_redactor.py` and `tests/integration/test_audits_api.py`.
- Policy/facts version recording and versioned re-audit history: `tests/integration/test_audits_api.py`.

The project does not implement the agreed durable queue, bounded worker pool, restart recovery, or queue overload control. Passing tests for database-level duplicate protection do not demonstrate those capabilities.
