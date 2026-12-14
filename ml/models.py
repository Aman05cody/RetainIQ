"""Deterministic CPU model families and bounded parameter sampling."""

from time import perf_counter

from lightgbm import LGBMClassifier
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import ParameterSampler, StratifiedKFold, cross_validate
from xgboost import XGBClassifier

from ml.config import SEED
from ml.preprocessing import pipeline_for

SPACES = {
    "logistic": {"C": [.03, .1, .3, 1., 3., 10.], "l1_ratio": [0., .5, 1.]},
    "forest": {"n_estimators": [100, 180], "max_depth": [4, 7, 11],
               "min_samples_leaf": [4, 10, 20], "max_features": ["sqrt", .65],
               "min_samples_split": [8, 16]},
    "xgboost": {"n_estimators": [90, 160, 230], "max_depth": [2, 3, 4],
                "learning_rate": [.03, .06, .10], "subsample": [.8, 1.],
                "colsample_bytree": [.7, 1.], "reg_lambda": [1., 5., 12.]},
    "lightgbm": {"n_estimators": [90, 150, 210], "max_depth": [3, 5], "num_leaves": [7, 12, 20],
                 "learning_rate": [.025, .05, .08], "min_child_samples": [22, 45, 70],
                 "colsample_bytree": [.7, 1.], "reg_lambda": [1., 4., 10.]},
}


def estimator(name, params, weighted):
    if name == "dummy":
        return DummyClassifier(strategy="prior")
    weight = "balanced" if weighted else None
    if name == "logistic":
        return LogisticRegression(solver="saga", random_state=SEED, max_iter=4000, tol=.001,
                                  penalty="elasticnet", class_weight=weight, **params)
    if name == "forest":
        return RandomForestClassifier(random_state=SEED, n_jobs=1, class_weight=weight, **params)
    if name == "xgboost":
        return XGBClassifier(tree_method="hist", device="cpu", eval_metric="logloss",
                             random_state=SEED, n_jobs=1, scale_pos_weight=2.5 if weighted else 1., **params)
    return LGBMClassifier(random_state=SEED, n_jobs=1, verbosity=-1, deterministic=True,
                         force_col_wise=True, scale_pos_weight=2.5 if weighted else 1., **params)


def optimize(name, x, y, config):
    start = perf_counter()
    folds = StratifiedKFold(n_splits=config.folds, shuffle=True, random_state=SEED)
    profiles = [(False, False), (False, True), (True, False), (True, True)]
    if name == "dummy":
        trials = [({}, False, False)]
    else:
        parameters = list(ParameterSampler(SPACES[name], n_iter=config.trials - 3, random_state=SEED))
        # A shared draw makes the first four profile comparisons controlled.
        trials = [(parameters[0], features, weight) for features, weight in profiles]
        trials += [(params, *profiles[(i + 1) % 4]) for i, params in enumerate(parameters[1:])]
    records = []
    for params, engineered, weighted in trials:
        spec = pipeline_for(estimator(name, params, weighted), name == "logistic", engineered)
        scores = cross_validate(spec, x, y, cv=folds, scoring={
            "ap": "average_precision", "roc": "roc_auc", "brier": "neg_brier_score",
        }, n_jobs=1, error_score="raise")
        records.append({
            "parameters": params, "engineered": engineered, "weighted": weighted,
            "ap_mean": float(scores["test_ap"].mean()), "ap_std": float(scores["test_ap"].std(ddof=1)),
            "ap_folds": scores["test_ap"].tolist(), "roc_mean": float(scores["test_roc"].mean()),
            "brier_mean": float(-scores["test_brier"].mean()), "fit_seconds": scores["fit_time"].tolist(),
        })
    best = max(records, key=lambda row: (row["ap_mean"], -row["ap_std"]))
    fitted = pipeline_for(estimator(name, best["parameters"], best["weighted"]), name == "logistic",
                          best["engineered"]).fit(x, y)
    return fitted, {"best": best, "trials": records, "training_seconds": perf_counter() - start}
