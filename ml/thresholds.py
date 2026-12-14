"""Validation-only cutoff selection and exploratory operating bands."""

import numpy as np


def optimize_thresholds(y, p, config):
    y, p = np.asarray(y, dtype=int), np.asarray(p, dtype=float)
    if len(y) != len(p) or set(y) != {0, 1} or not np.isfinite(p).all() or ((p <= 0) | (p >= 1)).any():
        raise ValueError("Expected both classes and finite scores strictly between 0 and 1.")
    positives = y.sum()
    negatives = len(y)-positives
    rows = []
    for limit in np.unique(np.r_[0., p, 1.]):
        flagged = p >= limit
        tp, alerts = int(y[flagged].sum()), int(flagged.sum())
        fp, fn = alerts-tp, int(positives-tp)
        precision = tp / alerts if alerts else 0.
        recall = tp / positives
        row = {
            "threshold": float(limit), "alerts": alerts, "alert_share": alerts / len(y),
            "precision": precision, "recall": float(recall), "fpr": float(fp / negatives),
            "fnr": float(fn / positives), "f1": float(2*tp / (2*tp+fp+fn)),
            "f2": float(5*tp / (5*tp+fp+4*fn)),
            "hypothetical_cost": float(config.contact_cost*alerts +
                                       config.missed_value*(fn + (1-config.effectiveness)*tp)),
        }
        rows.append(row)

    def pick(pool, key):
        return max(pool, key=key)

    recall_candidates = [r for r in rows if r["precision"] >= .35]
    precision_candidates = [r for r in rows if r["recall"] >= .25]
    policies = {
        "balanced": pick(rows, lambda r: (r["f1"], r["precision"], r["threshold"])),
        "recall": pick(recall_candidates, lambda r: (r["f2"], r["recall"], r["threshold"])) if recall_candidates else None,
        "precision": pick(precision_candidates, lambda r: (r["precision"], r["recall"], r["threshold"])) if precision_candidates else None,
        "capacity": pick([r for r in rows if r["alerts"] <= int(config.capacity*len(y))],
                         lambda r: (r["recall"], r["precision"], r["threshold"])),
        "cost": pick(rows, lambda r: (-r["hypothetical_cost"], r["precision"], r["threshold"])),
    }
    return policies, rows


def risk_bands(p):
    return np.quantile(p, [.50, .80, .95]).tolist()


def classify_risk(probability, boundaries):
    band = int(np.searchsorted(boundaries, probability, side="right"))
    return ["low", "moderate", "high", "critical"][band]
