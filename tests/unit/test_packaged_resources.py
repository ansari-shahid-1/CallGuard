"""Runtime resources must be included in wheel installs and stay in sync."""

from __future__ import annotations

from pathlib import Path

from callguard.config import POLICIES_DIR, SYNTHETIC_DATA_DIR
from callguard.policies.facts_loader import load_approved_facts
from callguard.policies.invariants_loader import load_invariant_catalogue
from callguard.policies.loader import load_policy_catalogue

REPOSITORY_ROOT = Path(__file__).parents[2]


def test_packaged_policy_and_synthetic_resources_match_repository_sources() -> None:
    """The package carries exact copies without changing canonical fixtures."""
    source_policies = REPOSITORY_ROOT / "policies"
    source_synthetic = REPOSITORY_ROOT / "data" / "synthetic"

    for filename in (
        "approved_facts.yaml",
        "invariants.yaml",
        "policy_catalogue.yaml",
    ):
        assert (POLICIES_DIR / filename).read_bytes() == (
            source_policies / filename
        ).read_bytes()

    source_files = sorted(source_synthetic.glob("*.json"))
    packaged_files = sorted(SYNTHETIC_DATA_DIR.glob("*.json"))
    assert [path.name for path in packaged_files] == [path.name for path in source_files]
    for source_path, packaged_path in zip(source_files, packaged_files, strict=True):
        assert packaged_path.read_bytes() == source_path.read_bytes()


def test_policy_facts_and_invariants_load_from_packaged_resource_paths() -> None:
    assert len(load_policy_catalogue().policies) == 5
    assert load_approved_facts().products.smartloan.interest_rate_percent == 8.0
    assert len(load_invariant_catalogue().invariants) == 11
