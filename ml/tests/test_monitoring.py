"""Test-only monitoring cohorts and activation receipts."""

import pytest

from ml.drift import compare
from ml.lifecycle import promotion_checks, review


def test_reference_bins_missingness_and_unseen_rates():
    numeric = {"kind": "numeric", "edges": [10.0], "counts": [150, 150, 0], "review_threshold": .25}
    assert compare([2.0] * 150 + [13.0] * 150, numeric)["score"] == 0
    shifted = compare([23.0] * 200 + [None] * 100, numeric)
    assert shifted["status"] == "review"
    assert shifted["missing_rate"] == pytest.approx(1 / 3)
    assert compare([3.0] * 12, numeric)["score"] is None
    categorical = {"kind": "categorical", "categories": ["A", "B"], "counts": [150, 150, 0, 0], "review_threshold": .1}
    changed = compare(["A"] * 100 + ["Other"] * 100 + [None] * 100, categorical)
    assert changed["unseen_rate"] == pytest.approx(1 / 3)
    assert changed["status"] == "review"


def test_review_and_rollback_require_expected_active(tmp_path, monkeypatch):
    def fixture_receipt(_registry, version):
        return {
            "version": version, "bundle_sha256": version, "source_sha256": "same",
            "split_sha256": "same", "feature_contract": {"inputs": ["sample"]},
            "validation": {"ap": .60, "brier": .15},
        }

    monkeypatch.setattr("ml.lifecycle.verify_candidate", fixture_receipt)
    receipt = tmp_path / "review.json"
    one, two = "1" * 16, "2" * 16
    assert review(tmp_path, receipt, "register", one, "Fixture operator", "Initial fixture", None)["active"] is None
    assert review(tmp_path, receipt, "promote", one, "Fixture operator", "Approve fixture", None)["active"] == one
    with pytest.raises(ValueError, match="changed"):
        review(tmp_path, receipt, "register", two, "Fixture operator", "Test stale review", None)
    review(tmp_path, receipt, "register", two, "Fixture operator", "Next fixture", one)
    assert review(tmp_path, receipt, "promote", two, "Fixture operator", "Approve fixture", one)["previous"] == one
    assert review(tmp_path, receipt, "rollback", None, "Fixture operator", "Practice rollback", two)["active"] == one
    with pytest.raises(ValueError, match="guardrail"):
        promotion_checks(fixture_receipt(None, one), {**fixture_receipt(None, two), "validation": {"ap": .4, "brier": .15}})
