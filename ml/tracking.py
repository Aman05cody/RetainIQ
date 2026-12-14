"""Local MLflow runs. A failed tracker is recorded separately from the bundle."""

import json
import os
from pathlib import Path

from ml.config import EXPERIMENT


def track(report, artifact: Path, store: Path):
    import mlflow

    os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"
    store.mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(store.resolve().as_uri())
    experiment = mlflow.set_experiment(EXPERIMENT)
    with mlflow.start_run(run_name=report["version"]) as parent:
        mlflow.log_params({
            "winner": report["selected"], "feature_set": report["feature_set"],
            "dataset_sha256": report["lineage"]["source_sha256"],
            "processed_sha256": report["lineage"]["processed_sha256"],
            "split_sha256": report["lineage"]["sha256"], "calibration": report["calibration"]["selected"],
            "decision_threshold": report["decision"]["threshold"], "threshold_mode": report["configuration"]["mode"],
            **{f"config_{key}": value for key, value in report["configuration"].items()},
        })
        mlflow.log_metrics({f"test_{name}": value for name, value in report["test"].items()
                            if isinstance(value, (int, float))})
        mlflow.log_artifacts(str(artifact), artifact_path="bundle")
        for name, candidate in report["candidates"].items():
            with mlflow.start_run(run_name=name, nested=True):
                best = candidate["search"]["best"]
                mlflow.log_params({**best["parameters"], "weighted": best["weighted"], "engineered": best["engineered"],
                                   "calibration": candidate["calibration"]})
                mlflow.log_metrics({
                    "training_seconds": candidate["search"]["training_seconds"],
                    "cv_ap_mean": best["ap_mean"], "cv_ap_std": best["ap_std"],
                    **{f"validation_{key}": value for key, value in candidate["validation"].items()
                       if isinstance(value, (int, float))},
                })
                mlflow.log_text(json.dumps(candidate, indent=2), "candidate.json")
        return {"status": "tracked", "experiment_id": experiment.experiment_id, "run_id": parent.info.run_id,
                "store": str(store)}
