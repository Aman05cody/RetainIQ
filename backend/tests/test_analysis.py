"""Deterministic analysis tests. Tiny constructed inputs are test fixtures only."""

import json

import pytest

pd = pytest.importorskip("pandas")
pytest.importorskip("scipy")
pytest.importorskip("sklearn")
pytest.importorskip("matplotlib")
pytest.importorskip("seaborn")
pytest.importorskip("plotly")

from retainiq.analysis.dataset import DATA_DIR, KEY, TARGET, split_customers, training_rows
from retainiq.analysis.explore import financials
from retainiq.analysis.features import INPUTS, candidate_transformer, engineer_features
from retainiq.analysis.statistics import categorical_test, holm, numerical_test, support_difference
from retainiq.analysis.report import build
from retainiq.data.pipeline import DATASET


def test_holm_and_statistics_effects():
    assert holm([.04, .001, .03, .2]).tolist() == pytest.approx([.09, .004, .09, .2])
    with pytest.raises(ValueError):
        holm([.02, float("nan")])
    cases = pd.DataFrame({"answer": ["A"] * 20 + ["B"] * 20,
                          TARGET: [True] * 15 + [False] * 5 + [True] * 5 + [False] * 15})
    result = categorical_test(cases, "answer")
    assert result["statistic"] == pytest.approx(10)
    assert result["effect"] == pytest.approx(.5)
    sparse = pd.DataFrame({"answer": ["A", "A", "A", "B", "B", "B"],
                           TARGET: [True, True, False, True, False, False]})
    assert categorical_test(sparse, "answer")["method"] == "Fisher exact"
    numeric = pd.DataFrame({"tenure": [1, 2, 3, 10, 11, 12], TARGET: [True] * 3 + [False] * 3})
    assert numerical_test(numeric, "tenure", ranks=True)["effect"] == pytest.approx(-1)
    mean = numerical_test(numeric, "tenure")
    assert mean["effect"] == pytest.approx(-9)
    assert mean["ci95"][0] < -9 < mean["ci95"][1]
    support = cases.rename(columns={"answer": "tech_support"}).replace({"tech_support": {"A": "Yes", "B": "No"}})
    assert support_difference(support) == support_difference(support)


def test_financial_units_missing_and_invalid():
    sample = pd.DataFrame({"monthly_charges": [10.11, 11.22, 8.03, None], TARGET: [True, False, True, False]})
    result = financials(sample)
    assert result["total_charge_units"] == 29.36
    assert result["churn_associated_charge_units"] == 18.14
    assert result["top_20pct_charge_share"] == pytest.approx(11.22 / 29.36)
    assert result["charge_rows"] == 3
    with pytest.raises(ValueError):
        financials(sample.assign(monthly_charges=-5))


def test_stateless_features_and_missing_values():
    flags = {name: "No" for name in INPUTS if name not in {
        "monthly_charges", "tenure_months", "contract", "internet_service"
    }}
    row = {**flags, "monthly_charges": 65.20, "tenure_months": 8, "contract": "Month-to-month",
           "internet_service": "DSL", "phone_service": "Yes", "tech_support": "Yes"}
    frame = pd.DataFrame([row, {**row, "tech_support": None}], index=[300, 301])
    first = engineer_features(frame.assign(**{KEY: "private", TARGET: True, "total_charges": 999}))
    second = candidate_transformer().transform(frame.assign(**{KEY: "other", TARGET: False}))
    pd.testing.assert_frame_equal(first, second)
    assert first.loc[300, "service_count"] == 3
    assert first.loc[300, "charge_per_adopted_service"] == pytest.approx(65.2 / 3)
    assert pd.isna(first.loc[301, "service_count"])
    assert not {KEY, TARGET, "total_charges"}.intersection(first)
    with pytest.raises(ValueError, match="contract"):
        engineer_features(frame.assign(contract="unknown"))


def test_split_integrity_is_order_independent_and_training_only():
    frame = pd.DataFrame({KEY: [f"key-{i}" for i in range(50)], TARGET: [True, False] * 25})
    membership = split_customers(frame)
    pd.testing.assert_frame_equal(membership, split_customers(frame.iloc[::-1]))
    assert membership[KEY].is_unique
    assert membership["split"].value_counts().to_dict() == {"train": 30, "validation": 10, "test": 10}
    joined = frame.merge(membership, on=KEY)
    assert all(joined.groupby("split")[TARGET].mean() == .5)
    assert set(training_rows(frame, membership)[KEY]).isdisjoint(membership.loc[membership["split"].eq("test"), KEY])
    with pytest.raises(ValueError):
        split_customers(pd.concat([frame, frame]))


def test_real_report_generation_is_reproducible(tmp_path, monkeypatch):
    import shutil
    for name in ("raw", "processed", "reports"):
        source = DATA_DIR / name / DATASET
        if not source.is_dir():
            pytest.skip("Acquire and prepare the pinned benchmark before this end-to-end report check.")
        for filename in ({"raw": ["manifest.json", "Telco-Customer-Churn.csv"],
                          "processed": ["customers.csv"], "reports": ["quality.json"]}[name]):
            dest = tmp_path / name / DATASET
            dest.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / filename, dest / filename)
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path))
    first = build(tmp_path)
    second = build(tmp_path)
    report = tmp_path / "reports" / "eda"
    assert first == second == json.loads((report / "analysis.json").read_text(encoding="utf-8"))
    assert first["descriptive"]["customers"] == 7043
    assert first["descriptive"]["finance"]["total_charge_units"] == 456116.60
    assert "26.54%" in (report / "analysis.md").read_text(encoding="utf-8")
    assert len(list((tmp_path / "reports" / "figures").glob("*.png"))) == 8
    assert (tmp_path / "reports" / "figures" / "contract_tenure.html").stat().st_size > 0


def test_sql_reconciles_the_verified_import():
    import os
    from retainiq.analysis.dataset import load_verified
    from retainiq.analysis.reconcile import reconcile
    from retainiq.core.config import Settings

    import_id = os.environ.get("RETAINIQ_ANALYSIS_IMPORT_ID")
    dsn = Settings().database_url if import_id else None
    if not import_id or not dsn:
        pytest.skip("Provide the locally verified import ID and authorized database login.")
    frame, manifest, quality = load_verified()
    result = reconcile(dsn.get_secret_value(), import_id, manifest, quality, frame)
    assert result["status"] == "matched"
    with pytest.raises(ValueError, match="does not match"):
        reconcile(dsn.get_secret_value(), "00000000-0000-0000-0000-000000000000", manifest, quality, frame)
