"""Metrics, outcome uncertainty, and group diagnostic tables."""

import numpy as np
from sklearn import metrics

from ml.config import SEED


def score(y, p, threshold=.5):
    y, p = np.asarray(y, dtype=int), np.asarray(p, dtype=float)
    predicted = p >= threshold
    tn, fp, fn, tp = metrics.confusion_matrix(y, predicted, labels=[0, 1]).ravel()
    precision, recall, _ = metrics.precision_recall_curve(y, p)
    return {
        "accuracy": float(metrics.accuracy_score(y, predicted)),
        "balanced_accuracy": float(metrics.balanced_accuracy_score(y, predicted)),
        "precision": float(metrics.precision_score(y, predicted, zero_division=0)),
        "recall": float(metrics.recall_score(y, predicted, zero_division=0)),
        "f1": float(metrics.f1_score(y, predicted, zero_division=0)),
        "f2": float(metrics.fbeta_score(y, predicted, beta=2, zero_division=0)),
        "specificity": float(tn / (tn + fp)),
        "roc_auc": float(metrics.roc_auc_score(y, p)),
        "ap": float(metrics.average_precision_score(y, p)),
        "pr_auc": float(metrics.auc(recall, precision)),
        "mcc": float(metrics.matthews_corrcoef(y, predicted)),
        "log_loss": float(metrics.log_loss(y, p, labels=[0, 1])),
        "brier": float(metrics.brier_score_loss(y, p)),
        "ece10": calibration_bins(y, p)[0],
        "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def calibration_bins(y, p):
    y, p = np.asarray(y), np.asarray(p)
    membership = np.minimum((p * 10).astype(int), 9)
    bins = [{"size": int(mask.sum()), "mean": float(p[mask].mean()), "observed": float(y[mask].mean())}
            for i in range(10) if (mask := (membership == i)).any()]
    ece = sum(row["size"] * abs(row["mean"] - row["observed"]) for row in bins) / len(y)
    return float(ece), bins


def make_curves(y, p):
    fpr, tpr, _ = metrics.roc_curve(y, p)
    precision, recall, _ = metrics.precision_recall_curve(y, p)
    return {"fpr": fpr.tolist(), "tpr": tpr.tolist(), "precision": precision.tolist(), "recall": recall.tolist()}


def bootstrap(y, p, replicates=800):
    rng = np.random.default_rng(SEED)
    y, p = np.asarray(y), np.asarray(p)
    strata = [np.flatnonzero(y == label) for label in [0, 1]]
    samples = [[metrics.roc_auc_score(y[ix], p[ix]), metrics.average_precision_score(y[ix], p[ix]),
                metrics.brier_score_loss(y[ix], p[ix])]
               for _ in range(replicates)
               if (ix := np.concatenate([rng.choice(s, len(s), replace=True) for s in strata])).size]
    return {name: np.quantile(values, [.025, .975]).tolist()
            for name, values in zip(("roc_auc", "ap", "brier"), np.asarray(samples).T)}


def group_diagnostics(frame, target, p, threshold):
    result = {}
    for column in ("gender", "senior_citizen"):
        groups = {}
        for label, group in frame.groupby(column, dropna=False):
            mask = frame.index.isin(group.index)
            y, pred = np.asarray(target[mask]), p[mask]
            pos, neg = int(y.sum()), int(len(y) - y.sum())
            row = {"n": len(y), "positive_n": pos, "negative_n": neg}
            if min(pos, neg) >= 20:
                s = score(y, pred, threshold)
                row.update(precision=s["precision"], recall=s["recall"], fpr=1-s["specificity"],
                           fnr=1-s["recall"], mean_probability=float(pred.mean()), observed=float(y.mean()),
                           brier=s["brier"], ece10=s["ece10"], small_group=min(pos, neg) < 50)
            else:
                row["metrics_withheld"] = "fewer than 20 positive or negative labels"
            groups[str(label)] = row
        result[column] = groups
    return result
