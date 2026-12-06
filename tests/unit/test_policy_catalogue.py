"""Unit tests for the Phase 1 policy catalogue YAML."""

from callguard.policies.loader import load_policy_catalogue


def test_policy_catalogue_marks_rule_based_detectors_active() -> None:
    """All five configured policies have bounded rule-based detectors."""
    catalogue = load_policy_catalogue()
    policy_ids = [policy.id for policy in catalogue.policies]

    assert policy_ids == [
        "POL-001",
        "POL-002",
        "POL-003",
        "POL-004",
        "POL-005",
    ]
    for policy in catalogue.policies:
        assert policy.status == "active"
        assert policy.detection_implemented is True
        assert set(policy.languages) == {"en", "hi", "hinglish"}
