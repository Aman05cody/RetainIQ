"""Probability maps fitted on the dedicated, disjoint calibration partition."""

import numpy as np
from scipy.special import logit
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

EPS = 1e-6


def clip(values):
    return np.clip(np.asarray(values, dtype=float), EPS, 1-EPS)


def fit_calibrators(y, p):
    p = clip(p)
    return {
        "raw": None,
        "sigmoid": LogisticRegression(C=10., solver="lbfgs").fit(logit(p).reshape(-1, 1), y),
        "isotonic": IsotonicRegression(out_of_bounds="clip").fit(p, y),
    }


def probabilities(kind, model, raw):
    p = clip(raw)
    if kind == "raw":
        return p
    if kind == "sigmoid":
        return clip(model.predict_proba(logit(p).reshape(-1, 1))[:, 1])
    if kind == "isotonic":
        return clip(model.predict(p))
    raise ValueError("Unknown calibration method.")
