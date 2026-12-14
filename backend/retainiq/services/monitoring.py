"""Observed monitoring data for one authorized workspace and active model."""

from collections import Counter

from ml.drift import MIN_KNOWN, compare, load_reference
from retainiq.schemas.platform import Filters

COHORT_LIMIT = 2000
PREDICTION_LIMIT = 5000


def snapshot(scope):
    version = scope.runtime.settings.model_version
    report = getattr(scope.runtime, "model_report", None) or {}
    source_hash = report.get("lineage", {}).get("source_sha256")
    reference = load_reference(version, source_hash)
    sample, cohort = scope.store.customers(Filters(), demo=scope.demo, sample_limit=COHORT_LIMIT + 1)
    truncated = len(sample) > COHORT_LIMIT
    sample = sample[:COHORT_LIMIT]
    if scope.demo:
        scores = [
            {"score": r["propensity"], "risk": r["risk_category"]}
            for r in sample if r["propensity"] is not None
        ]
        prediction_window = "Current benchmark projection sample"
        prediction_truncated = truncated
    else:
        events = scope.store.connection.execute(
            """
            select payload->>'churn_probability' as score, payload->>'risk_category' as risk
            from retainiq.api_predictions
            where organization_id=%s and model_version=%s and created_at >= now() - interval '30 days'
            order by created_at desc, id desc limit %s
            """,
            (scope.org, version, PREDICTION_LIMIT + 1),
        ).fetchall()
        prediction_truncated = len(events) > PREDICTION_LIMIT
        scores = events[:PREDICTION_LIMIT]
        prediction_window = "Saved predictions in the last 30 days"
    fields = {}
    score_drift = None
    if reference:
        for name, spec in reference["fields"].items():
            if name == "propensity":
                score_drift = compare([row["score"] for row in scores], spec)
            else:
                fields[name] = compare([row.get(name) for row in sample], spec)
    return {
        "model_version": version,
        "artifact_available": scope.runtime.models is not None,
        "dataset_import": str(cohort["import_id"]) if cohort and cohort.get("import_id") else None,
        "reference": reference["reference"] if reference else None,
        "reference_source_sha256": source_hash if reference else None,
        "feature_sample_size": len(sample),
        "feature_sample_truncated": truncated,
        "windows": {"features": "Current public benchmark sample" if scope.demo else "Latest authorized snapshot and manual records", "predictions": prediction_window},
        "minimum_known_values": MIN_KNOWN,
        "feature_drift": fields,
        "prediction_drift": score_drift,
        "prediction_sample_size": len(scores),
        "prediction_sample_truncated": prediction_truncated,
        "risk_counts": dict(Counter(row["risk"] or "unknown" for row in scores)),
        "inference_activity": scope.runtime.prediction_activity(scope.org),
        "evaluation": {key: report["test"][key] for key in ("roc_auc", "ap", "brier", "ece10")
                       if key in report.get("test", {})},
        "performance": "unavailable_without_matured_prospective_outcomes",
        "demo_overlaps_reference": scope.demo,
    }
