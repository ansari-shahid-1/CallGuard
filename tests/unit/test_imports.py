"""Smoke tests verifying Phase 1 package imports."""

import importlib


def test_import_callguard_packages() -> None:
    """All Phase 1 packages should import without side effects or errors."""
    modules = [
        "callguard",
        "callguard.config",
        "callguard.api",
        "callguard.api.app",
        "callguard.dashboard",
        "callguard.ingest",
        "callguard.ingest.schema",
        "callguard.normalize",
        "callguard.normalize.normalizer",
        "callguard.policies",
        "callguard.policies.loader",
        "callguard.detectors",
        "callguard.decision",
        "callguard.redact",
        "callguard.storage",
        "callguard.evaluation",
    ]
    for module_name in modules:
        imported = importlib.import_module(module_name)
        assert imported is not None
