"""Constructed values are synthetic test fixtures. Only the separate integration check uses IBM data."""

import json
import os

import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression

from retainiq.analysis.features import INPUTS
from retainiq.data.pipeline import INTERNET_ADDONS
from ml.calibration import fit_calibrators, probabilities
from ml.config import TrainingConfig
from ml.dataset import partitions
from ml.inference import InferenceService
from ml.preprocessing import pipeline_for
from ml.registry import DEFAULT_REGISTRY, finalize, load_bundle
from ml.thresholds import classify_risk, optimize_thresholds


@pytest.fixture
def records():
    return [{"tenure_months": i+1, "monthly_charges": 30+i, "internet_service": "DSL",
             "contract": "Month-to-month" if i % 3 else "Two year", "phone_service": "Yes",
             "multiple_lines": "No", **{addon: "Yes" if i % 2 else "No" for addon in INTERNET_ADDONS}}
            for i in range(30)]


@pytest.fixture
def bundle(records):
    frame = pd.DataFrame(records, columns=INPUTS)
    pipeline = pipeline_for(LogisticRegression(), linear=True, engineered=True).fit(
        frame, np.arange(len(frame)) % 2)
    return {"version": "1"*16, "family": "logistic", "pipeline": pipeline, "calibration": "raw",
            "calibrator": None, "threshold": .45, "risk_bands": [.25, .5, .75],
            "ranges": {"tenure_months": [1, 30], "monthly_charges": [30, 59]},
            "background": pipeline[:-1].transform(frame.iloc[:10])}


def test_preprocessing_order_imputation_and_exclusions(records, bundle):
    sample = pd.DataFrame(records[:2])
    pipeline = bundle["pipeline"]
    first = pipeline.predict_proba(sample)
    reversed_fields = sample.assign(observed_churn=True, source_customer_key="leak", gender="ignored")
    second = pipeline.predict_proba(reversed_fields[list(reversed(reversed_fields.columns))])
    np.testing.assert_array_equal(first, second)
    assert pipeline.named_steps["encode"].named_transformers_["num"].named_steps["impute"].statistics_[0] == 15.5
    sample.loc[0, "monthly_charges"] = None
    assert np.isfinite(pipeline.predict_proba(sample)).all()
    with pytest.raises(KeyError):
        pipeline.predict_proba(sample.drop(columns="monthly_charges"))


def test_batch_single_reproducibility_and_structured_invalid(records, bundle):
    service = InferenceService(bundle)
    one = service.predict(records[0])
    missing = {"contract": "Unseen contract", "tenure_months": 99}
    bad = {"internet_service": "No", "tech_support": "Yes"}
    batch = service.predict_batch([records[0], missing, bad, {"tenure_months": -1}, {"observed_churn": True}])
    # Single-row and batched linear algebra can round differently across BLAS builds.
    assert one["churn_probability"] == pytest.approx(batch[0]["churn_probability"], rel=0, abs=1e-12)
    assert 0 < batch[1]["churn_probability"] < 1
    assert any("unknown category" in warning for warning in batch[1]["warnings"])
    assert any("outside the training range" in warning for warning in batch[1]["warnings"])
    assert [row["error"]["code"] for row in batch[2:]] == [
        "incompatible_services", "invalid_number", "unexpected_fields"
    ]
    assert one["prediction_horizon_days"] is None
    assert service.predict({})["error"]["code"] == "no_supported_features"


def test_shap_additivity_and_counterfactual(records, bundle):
    service = InferenceService(bundle)
    result = service.predict(records[1], explain=True)
    why = result["explanation"]
    assert why["scale"] == "raw_log_odds"
    assert why["baseline"] + sum(why["all_contributions"].values()) == pytest.approx(why["raw_output"])
    assert why["max_batch_additivity_residual"] < 1e-8
    scenario = service.simulate(records[1], {"contract": "Two year"})
    assert scenario["probability_delta"] == pytest.approx(
        scenario["modified"]["churn_probability"] - result["churn_probability"])
    assert scenario["modified"]["explanation"]["all_contributions"]
    assert service.simulate(records[1], {"internet_service": "No"})["error"]["code"] == "incompatible_services"
    assert service.simulate(records[1], {"tenure_months": 20})["error"]["code"] == "invalid_scenario"


def test_calibration_thresholds_risk_and_configuration():
    y = np.array([0, 1, 0, 1, 0, 1])
    p = np.array([.08, .86, .19, .60, .39, .72])
    for kind, calibration in fit_calibrators(y, p).items():
        result = probabilities(kind, calibration, np.array([0., .3, .7, 1.]))
        assert ((result > 0) & (result < 1)).all()
        assert np.all(np.diff(result) >= 0)
    config = TrainingConfig(capacity=.2)
    choices, grid = optimize_thresholds(y, p, config)
    assert choices["balanced"]["f1"] == 1
    assert choices["capacity"]["alerts"] <= 1
    assert choices["cost"]["hypothetical_cost"] == min(row["hypothetical_cost"] for row in grid)
    assert classify_risk(.5, [.25, .5, .75]) == "high"
    with pytest.raises(ValueError):
        TrainingConfig(folds=12)
    with pytest.raises(ValueError):
        optimize_thresholds(y, p*2, config)


def test_registry_verifies_before_deserialization(tmp_path, records, bundle):
    stage = tmp_path / "stage"
    stage.mkdir()
    joblib.dump(bundle, stage / "bundle.joblib")
    output = finalize(stage, tmp_path, bundle["version"])
    assert output.exists()
    original = InferenceService(bundle).predict(records[0])["churn_probability"]
    assert InferenceService(load_bundle(tmp_path, bundle["version"])).predict(records[0])["churn_probability"] == original
    (output / "bundle.joblib").write_bytes(b"changed")
    with pytest.raises(ValueError, match="integrity"):
        load_bundle(tmp_path, bundle["version"])
    with pytest.raises(ValueError, match="version"):
        load_bundle(tmp_path, "../escape")


def test_pinned_partition_and_subpartition_integrity():
    groups, lineage = partitions()
    assert {k: len(v) for k, v in groups.items()} == {"train": 4225, "calibration": 704, "validation": 705, "test": 1409}
    ids = set()
    for group in groups.values():
        assert not ids.intersection(group.index)
        ids.update(group.index)
    assert len(ids) == 7043
    assert len(lineage["sha256"]) == 64


def test_executed_bundle_and_example():
    version = os.environ.get("RETAINIQ_ML_VERSION")
    if not version:
        pytest.skip("Run the training workflow and set RETAINIQ_ML_VERSION.")
    output = DEFAULT_REGISTRY / version
    report = json.loads((output / "report.json").read_text())
    case = json.loads((output / "example_input.json").read_text())
    original = json.loads((output / "example_prediction.json").read_text())
    fresh = InferenceService.from_registry(DEFAULT_REGISTRY, version).predict(case, explain=True)
    assert fresh["churn_probability"] == original["churn_probability"]
    assert fresh["explanation"]["max_batch_additivity_residual"] < 2e-4
    assert report["test"]["ap"] > report["prevalence"]["test"]
    assert sum(report["test"]["confusion"].values()) == 1409
