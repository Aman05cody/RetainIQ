"""Train, select and freeze benchmark models before one held-out evaluation."""

import argparse
import hashlib
import importlib.metadata as metadata
import json
import os
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

# Bound native libraries before importing NumPy or the boosters.
for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import joblib
import numpy as np
import pandas as pd
import psutil
from sklearn.model_selection import StratifiedKFold, learning_curve

from retainiq.analysis.dataset import TARGET
from retainiq.analysis.features import INPUTS
from retainiq.data.pipeline import sha256, write_json
from ml.calibration import fit_calibrators, probabilities
from ml.config import MODES, SEED, TrainingConfig
from ml.dataset import partitions
from ml.evaluation import bootstrap, calibration_bins, group_diagnostics, make_curves, score
from ml.figures import diagnostics, shap_figures
from ml.inference import CATEGORIES, InferenceService
from ml.models import SPACES, optimize
from ml.preprocessing import BASE_NUM, business_columns
from ml.registry import DEFAULT_REGISTRY, ROOT, finalize, load_bundle
from ml.thresholds import optimize_thresholds, risk_bands
from ml.tracking import track

FAMILIES = ["dummy", *SPACES]
DEPS = ["numpy", "pandas", "scipy", "scikit-learn", "joblib", "lightgbm", "xgboost-cpu", "shap",
        "numba", "mlflow-skinny", "matplotlib"]


def xy(rows):
    return rows.loc[:, INPUTS], rows[TARGET].astype(int)


def selection(rows):
    viable = [name for name in FAMILIES[1:] if rows[name]["validation"]["ap"] > rows["dummy"]["validation"]["ap"]]
    if not viable:
        raise ValueError("No evaluated model beats the prevalence baseline.")
    best_cv = max(rows[n]["search"]["best"]["ap_mean"] for n in viable)
    best_ap = max(rows[n]["validation"]["ap"] for n in viable)
    shortlist = [n for n in viable if rows[n]["search"]["best"]["ap_mean"] >= best_cv-.025
                 and rows[n]["validation"]["ap"] >= best_ap-.008]
    if not shortlist:
        shortlist = [max(viable, key=lambda name: rows[name]["validation"]["ap"])]
    best_brier = min(rows[n]["validation"]["brier"] for n in shortlist)
    viable = [n for n in shortlist if rows[n]["validation"]["brier"] <= best_brier+.005]
    ranks = {"logistic": 0, "forest": 1, "xgboost": 2, "lightgbm": 2}
    winner = min(viable, key=lambda n: (ranks[n], rows[n]["search"]["best"]["ap_std"], rows[n]["milliseconds_per_256"]))
    return winner, {"shortlist": shortlist, "competitive": viable,
                    "rationale": "Require AP above dummy, shortlist within .008 validation and .025 CV AP; "
                                 "keep Brier within .005, then prefer fewer operational components, stability and latency."}


def measure(fn, repeats=1):
    t = perf_counter()
    for _ in range(repeats):
        fn()
    return 1000*(perf_counter()-t)/repeats


def train(config, registry, tracking_store):
    started = perf_counter()
    data, lineage = partitions()
    training, fit_calibration, validation = [xy(data[n]) for n in ("train", "calibration", "validation")]
    dependencies = {package: metadata.version(package) for package in DEPS}
    source_paths = [*sorted((ROOT / "ml").glob("*.py")),
                    ROOT / "backend/retainiq/analysis/features.py", ROOT / "backend/uv.lock"]
    code = {p.relative_to(ROOT).as_posix(): sha256(p) for p in source_paths}
    experiment_config = {"configuration": asdict(config), "lineage": lineage, "dependencies": dependencies,
                         "code_sha256": code, "seed": SEED}
    version = hashlib.sha256(json.dumps(experiment_config, sort_keys=True).encode()).hexdigest()[:16]
    registry.mkdir(parents=True, exist_ok=True)
    if (registry/version).exists():
        raise FileExistsError(f"Version {version} is already frozen. Use a separate registry for a repeat experiment.")
    candidate_reports, candidates, validation_scores = {}, {}, {}
    for family in FAMILIES:
        pipeline, search = optimize(family, *training, config)
        raw_fit = pipeline.predict_proba(fit_calibration[0])[:, 1]
        raw_val = pipeline.predict_proba(validation[0])[:, 1]
        maps = fit_calibrators(fit_calibration[1], raw_fit)
        variants = {kind: probabilities(kind, model, raw_val) for kind, model in maps.items()}
        measured = {kind: score(validation[1], prob) for kind, prob in variants.items()}
        chosen = min(measured, key=lambda method: (measured[method]["brier"], measured[method]["log_loss"]))
        candidate_reports[family] = {
            "search": search, "calibration": chosen, "validation": measured[chosen],
            "calibration_scores": measured,
            "milliseconds_per_256": measure(lambda: pipeline.predict_proba(validation[0].iloc[:256]), 5),
        }
        validation_scores[family] = variants[chosen]
        candidates[family] = pipeline, maps, variants
        print(f"Compared {family} · CV AP {search['best']['ap_mean']:.4f} · validation AP {measured[chosen]['ap']:.4f}",
              flush=True)

    selected, why = selection(candidate_reports)
    pipeline, maps, variants = candidates[selected]
    kind = candidate_reports[selected]["calibration"]
    p_val = validation_scores[selected]
    policies, grid = optimize_thresholds(validation[1], p_val, config)
    decision = policies[config.mode]
    if decision is None:
        raise ValueError("No validation threshold met the selected operating constraints.")
    sample = training[0].sample(n=min(64, len(training[0])), random_state=SEED)
    bundle = {"version": version, "family": selected, "pipeline": pipeline, "calibration": kind,
              "calibrator": maps[kind], "threshold": decision["threshold"], "risk_bands": risk_bands(p_val),
              "ranges": {field: [float(training[0][field].min()), float(training[0][field].max())]
                         for field in BASE_NUM}, "background": pipeline[:-1].transform(sample)}
    best = candidate_reports[selected]["search"]["best"]
    schema = {"inputs": INPUTS, "numerics": BASE_NUM, "categories": CATEGORIES, "feature_set":
              "engineered" if best["engineered"] else "baseline", "transformed_groups": business_columns(pipeline),
              "excluded": sorted(set(data["train"].columns) - set(INPUTS)), "timing": "unverified benchmark snapshot"}
    with TemporaryDirectory(dir=registry) as scratch:
        staged = Path(scratch) / version
        staged.mkdir()
        figures = staged / "figures"
        figures.mkdir()
        # Serialize the winner and policy before accessing final-test labels or scoring.
        joblib.dump(bundle, staged / "bundle.joblib", compress=3)
        write_json(staged / "frozen.json", {**experiment_config, "version": version, "selected": selected,
                   "selection": why, "best": best, "calibration": kind, "decision": decision,
                   "risk_bands": bundle["risk_bands"], "bundle_sha256": sha256(staged/"bundle.joblib")})
        write_json(staged / "features.json", schema)
        x_test, y_test = xy(data["test"])
        raw_test = pipeline.predict_proba(x_test)[:, 1]
        p_test = probabilities(kind, maps[kind], raw_test)
        report = {**experiment_config, "version": version, "selected": selected, "selection": why, "feature_set":
                  schema["feature_set"], "sizes": {key: len(frame) for key, frame in data.items()},
                  "prevalence": {key: float(frame[TARGET].mean()) for key, frame in data.items()},
                  "candidates": candidate_reports, "decision": decision, "threshold_modes": policies,
                  "threshold_grid": grid, "risk_bands": bundle["risk_bands"],
                  "calibration": {"selected": kind, "validation_reliability": {
                      name: calibration_bins(validation[1], prob)[1] for name, prob in variants.items()}},
                  "test": score(y_test, p_test, decision["threshold"]), "test_ci95": bootstrap(y_test, p_test),
                  "curves": {"validation": make_curves(validation[1], p_val), "test": make_curves(y_test, p_test)},
                  "fairness": group_diagnostics(data["test"], y_test, p_test, decision["threshold"])}
        sizes, fit_scores, fold_scores = learning_curve(
            pipeline, *training, train_sizes=[.35, .65, 1.], scoring="average_precision",
            cv=StratifiedKFold(3, shuffle=True, random_state=SEED), n_jobs=1, error_score="raise",
            shuffle=True, random_state=SEED,
        )
        report["learning_curve"] = {"sizes": sizes.tolist(), "train_ap": fit_scores.mean(axis=1).tolist(),
                                    "cv_ap": fold_scores.mean(axis=1).tolist()}
        service = InferenceService(bundle)
        example_frame = validation[0].iloc[:min(128, len(validation[0]))]
        records = example_frame.to_dict("records")
        one_ms = measure(lambda: service.predict(records[0]), 25)
        records_256 = validation[0].iloc[:256].to_dict("records")
        batch_ms = measure(lambda: service.predict_batch(records_256), 6)
        start = perf_counter()
        example = service.predict(records[0], explain=True)
        explain_cold = 1000*(perf_counter()-start)
        explain_warm = measure(lambda: service.predict(records[0], explain=True), 12)
        explanations, residual = service.engine.grouped(example_frame)
        global_importance = dict(zip(explanations.feature_names, np.abs(explanations.values).mean(axis=0).tolist()))
        change = {"contract": "Two year" if records[0]["contract"] != "Two year" else "Month-to-month"}
        scenario = service.simulate(records[0], change)
        report["shap"] = {"scale": service.engine.scale, "max_grouped_residual": residual,
                          "sample": len(example_frame), "importance": global_importance}
        report["performance"] = {"single_ms": one_ms, "batch_256_ms": batch_ms,
                                 "warm_explanation_ms": explain_warm, "cold_explanation_ms": explain_cold,
                                 "bundle_bytes": (staged/"bundle.joblib").stat().st_size,
                                 "process_rss_mib": psutil.Process().memory_info().rss/2**20}
        write_json(staged / "example_input.json", records[0])
        write_json(staged / "example_prediction.json", example)
        write_json(staged / "example_changes.json", change)
        write_json(staged / "example_scenario.json", scenario)
        diagnostics(report, figures)
        shap_figures(explanations, service.engine.scale, figures)
        report["performance"]["total_seconds_before_tracking"] = perf_counter()-started
        write_json(staged / "report.json", report)
        artifact = finalize(staged, registry, version)
    load_bundle(registry, version)
    print(f"Frozen and verified {version}", flush=True)
    try:
        tracking = track(report, artifact, tracking_store)
    except Exception as error:
        tracking = {"status": "failed", "error_type": type(error).__name__}
        print(f"Tracking failed separately from the published bundle: {type(error).__name__}", flush=True)
    write_json(registry / f"{version}.tracking.json", tracking)
    return artifact, tracking


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--tracking-store", type=Path, default=ROOT/"mlruns")
    parser.add_argument("--trials", type=int, default=6)
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--mode", choices=MODES, default="balanced")
    parser.add_argument("--capacity", type=float, default=.20)
    parser.add_argument("--contact-cost", type=float, default=1.)
    parser.add_argument("--missed-value", type=float, default=10.)
    parser.add_argument("--effectiveness", type=float, default=.20)
    args = parser.parse_args()
    config = TrainingConfig(args.trials, args.folds, args.mode, args.capacity, args.contact_cost, args.missed_value,
                            args.effectiveness)
    artifact, tracking = train(config, args.registry, args.tracking_store)
    print(json.dumps({"artifact": str(artifact), "tracking": tracking}))
    return int(tracking["status"] != "tracked")


if __name__ == "__main__":
    raise SystemExit(main())
