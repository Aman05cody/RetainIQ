"""Python bench inference, structured errors, risk tiers and sensitivity scenarios."""

from datetime import UTC, datetime
from math import isfinite
from numbers import Real

import pandas as pd

from retainiq.analysis.dataset import SERVICE
from retainiq.analysis.features import INPUTS
from retainiq.data.pipeline import COLUMNS, INTERNET_ADDONS
from ml.calibration import probabilities
from ml.explain import ExplanationEngine
from ml.preprocessing import BASE_NUM
from ml.registry import load_bundle
from ml.thresholds import classify_risk

CATEGORIES = {field["name"]: field["values"] for field in COLUMNS if field["name"] in INPUTS
              and field["type"] == "category"}


class InputError(ValueError):
    def __init__(self, code, message, field=None):
        super().__init__(message)
        self.payload = {"code": code, "message": message, "field": field}


def validate(record, ranges):
    if not isinstance(record, dict):
        raise InputError("invalid_object", "Each customer record must be an object.")
    unexpected = set(record) - set(INPUTS) - {"customer_id"}
    if unexpected:
        raise InputError("unexpected_fields", "Input includes fields outside the benchmark contract.")
    identifier = record.get("customer_id")
    if identifier is not None and (not isinstance(identifier, str) or not 1 <= len(identifier.strip()) <= 128):
        raise InputError("invalid_id", "Customer identifier must contain 1–128 characters.", "customer_id")
    row, warnings = {}, []
    for field in INPUTS:
        value = record.get(field)
        if value is None:
            row[field] = None
            continue
        if field in BASE_NUM:
            if (isinstance(value, bool) or not isinstance(value, Real) or value < 0
                    or value > 999_999_999_999.99 or not isfinite(value)
                    or field == "tenure_months" and (value % 1 or value > 2147483647)):
                raise InputError("invalid_number", "Expected a finite nonnegative number within the supported range.", field)
            if field in ranges and not ranges[field][0] <= value <= ranges[field][1]:
                warnings.append(f"{field}: outside the training range")
            row[field] = float(value)
        else:
            if not isinstance(value, str) or not 1 <= len(value.strip()) <= 100:
                raise InputError("invalid_category", "Expected a nonempty categorical string.", field)
            known = {item.casefold(): item for item in CATEGORIES[field]}
            row[field] = known.get(value.strip().casefold())
            if row[field] is None:
                warnings.append(f"{field}: unknown category treated as missing")
    if all(value is None for value in row.values()):
        raise InputError("no_supported_features", "Provide at least one known predictor.")
    phone, lines = row["phone_service"], row["multiple_lines"]
    if phone is not None and lines is not None and ((phone == "No") != (lines == "No phone service")):
        raise InputError("incompatible_services", "Additional lines contradict the phone subscription.", "multiple_lines")
    internet = row["internet_service"]
    for addon in INTERNET_ADDONS:
        if internet is not None and row[addon] is not None and ((internet == "No") != (row[addon] == "No internet service")):
            raise InputError("incompatible_services", "The add-on contradicts the internet subscription.", addon)
    missing = [field for field, value in row.items() if value is None]
    if missing:
        warnings.append("Missing or unsupported fields imputed: " + ", ".join(missing))
    return row, warnings


class InferenceService:
    def __init__(self, bundle):
        self.bundle = bundle
        self.engine = None

    @classmethod
    def from_registry(cls, registry, version):
        return cls(load_bundle(registry, version))

    def _predict(self, validated, explain):
        if not validated:
            return []
        pipeline = self.bundle["pipeline"]
        valid_frame = pd.DataFrame([row for row, _, _ in validated], columns=INPUTS)
        raw = pipeline.predict_proba(valid_frame)[:, 1]
        chosen = self.bundle["calibration"]
        p = probabilities(chosen, self.bundle["calibrator"], raw)
        threshold = self.bundle["threshold"]
        explanations = [None] * len(p)
        if explain:
            if self.engine is None:
                self.engine = ExplanationEngine(pipeline, self.bundle["family"], self.bundle["background"])
            explanations = self.engine.summarize(valid_frame)
        now = datetime.now(UTC).isoformat()
        return [{
            "customer_id": identifier, "churn_probability": float(prob), "predicted_class": int(prob >= threshold),
            "risk_category": classify_risk(prob, self.bundle["risk_bands"]), "decision_threshold": threshold,
            "model_version": self.bundle["version"], "prediction_timestamp": now,
            "calibration": chosen, "scope": "benchmark_churn_propensity", "prediction_horizon_days": None,
            "warnings": warnings, "explanation": explanation,
        } for (_, warnings, identifier), prob, explanation in zip(validated, p, explanations)]

    def predict(self, record, explain=False):
        return self.predict_batch([record], explain)[0]

    def predict_batch(self, records, explain=False):
        if not isinstance(records, list) or len(records) > 10_000 or explain and len(records) > 256:
            raise InputError("invalid_batch", "Supply at most 10,000 records, or 256 with explanations.")
        results, rows, positions = [None] * len(records), [], []
        for i, record in enumerate(records):
            try:
                row, warnings = validate(record, self.bundle["ranges"])
            except InputError as error:
                results[i] = {"error": error.payload}
                continue
            rows.append((row, warnings, record.get("customer_id")))
            positions.append(i)
        for i, result in zip(positions, self._predict(rows, explain)):
            results[i] = result
        return results

    def simulate(self, record, changes, explain=True):
        try:
            if not isinstance(changes, dict) or not changes or set(changes) - (set(INPUTS) - {"tenure_months"}):
                raise InputError("invalid_scenario", "Change only supported contract, charge or service fields.")
            if not isinstance(record, dict):
                raise InputError("invalid_object", "Each customer record must be an object.")
            unknown_changes = [name for name, value in changes.items()
                               if name in CATEGORIES and (not isinstance(value, str)
                               or value.strip().casefold() not in {item.casefold() for item in CATEGORIES[name]})]
            if unknown_changes or any(value is None for value in changes.values()):
                raise InputError("invalid_scenario", "Scenario edits require known categories and explicit values.")
            before, after = self.predict_batch([record, {**record, **changes}], explain)
        except InputError as error:
            return {"error": error.payload}
        if "error" in before or "error" in after:
            return {"error": (after if "error" in after else before)["error"]}
        warnings = list(dict.fromkeys([*before["warnings"], *after["warnings"]]))
        if "monthly_charges" not in changes and (set(changes) & (set(SERVICE) | {"contract", "internet_service"})):
            warnings.append("Listed charge was held fixed. The system does not estimate prices for edited bundles.")
        return {"original": before, "modified": after,
                "probability_delta": after["churn_probability"] - before["churn_probability"],
                "scope": "model_sensitivity_without_causal_validation", "warnings": warnings}
