"""Exploratory tests, effect sizes and reproducible uncertainty summaries."""

import numpy as np
import pandas as pd
from scipy import stats

from retainiq.analysis.dataset import SEED, TARGET

ALPHA = .05


def holm(p_values):
    values = np.asarray(p_values, dtype=float)
    if values.ndim != 1 or not np.isfinite(values).all() or ((values < 0) | (values > 1)).any():
        raise ValueError("Expected a vector of finite probabilities in [0, 1].")
    order = np.argsort(values)
    adjusted = np.empty_like(values)
    adjusted[order] = np.minimum(1., np.maximum.accumulate(values[order] * np.arange(len(values), 0, -1)))
    return adjusted


def cramer_v(table, chi2=None):
    array = np.asarray(table)
    if array.ndim != 2 or min(array.shape) < 2 or array.sum() == 0:
        return None
    if chi2 is None:
        chi2 = stats.chi2_contingency(array, correction=False).statistic
    return float(np.sqrt(chi2 / (array.sum() * (min(array.shape) - 1))))


def categorical_test(data, column):
    complete = data[[column, TARGET]].dropna()
    table = pd.crosstab(complete[column], complete[TARGET])
    if min(table.shape) < 2:
        raise ValueError(f"{column}: two or more populated categories and outcomes are required.")
    result = stats.chi2_contingency(table, correction=False)
    minimum = float(result.expected_freq.min())
    if minimum < 5:
        if table.shape != (2, 2):
            raise ValueError(f"{column}: sparse cells require a preplanned exact or permutation test.")
        exact = stats.fisher_exact(table)
        return {"method": "Fisher exact", "statistic": float(exact.statistic), "p": float(exact.pvalue),
                "effect": cramer_v(table, result.statistic), "effect_name": "Cramér’s V",
                "min_expected": minimum, "n": len(complete)}
    return {"method": "Pearson χ²", "statistic": float(result.statistic), "p": float(result.pvalue),
            "effect": cramer_v(table, result.statistic), "effect_name": "Cramér’s V",
            "min_expected": minimum, "df": result.dof, "n": len(complete)}


def numerical_test(data, column, ranks=False):
    complete = data[[column, TARGET]].dropna()
    churn = complete.loc[complete[TARGET], column].to_numpy(dtype=float)
    retained = complete.loc[~complete[TARGET], column].to_numpy(dtype=float)
    if min(len(churn), len(retained)) < 2 or not np.isfinite(np.r_[churn, retained]).all():
        raise ValueError("Two groups with at least two finite values are required.")
    if ranks:
        result = stats.mannwhitneyu(churn, retained, alternative="two-sided", method="asymptotic")
        effect = 2 * result.statistic / (len(churn) * len(retained)) - 1
        interval = None
        effect_name, method = "rank-biserial r (churn minus retained)", "Mann–Whitney U"
    else:
        result = stats.ttest_ind(churn, retained, equal_var=False)
        effect = churn.mean() - retained.mean()
        interval = list(map(float, result.confidence_interval()))
        effect_name, method = "mean difference (churn minus retained)", "Welch t"
    if not np.isfinite([result.statistic, result.pvalue, effect]).all():
        raise ValueError("Test is undefined for these distributions.")
    return {"method": method, "statistic": float(result.statistic), "p": float(result.pvalue),
            "effect": float(effect), "effect_name": effect_name, "ci95": interval, "n": len(complete),
            "group_churn": float(np.median(churn) if ranks else churn.mean()),
            "group_retained": float(np.median(retained) if ranks else retained.mean())}


def support_difference(eligible):
    count = eligible.groupby("tech_support")[TARGET].agg(["sum", "count"])
    yes, no = count.loc["Yes"], count.loc["No"]
    rate_yes, rate_no = yes["sum"] / yes["count"], no["sum"] / no["count"]
    rng = np.random.default_rng(SEED)
    diff = rng.binomial(yes["count"], rate_yes, 4000) / yes["count"]
    diff -= rng.binomial(no["count"], rate_no, 4000) / no["count"]
    return {"yes_rate": float(rate_yes), "no_rate": float(rate_no), "difference": float(rate_yes - rate_no),
            "yes_n": int(yes["count"]), "no_n": int(no["count"]),
            "ci95": list(map(float, np.quantile(diff, [.025, .975])))}


def tests(data):
    internet = data.loc[data["internet_service"].isin(["DSL", "Fiber optic"])]
    results = {
        "contract": categorical_test(data, "contract"),
        "tenure": numerical_test(data, "tenure_months", ranks=True),
        "charges": numerical_test(data, "monthly_charges"),
        "support": categorical_test(internet, "tech_support"),
        "payment": categorical_test(data, "payment_method"),
    }
    for result, adjusted in zip(results.values(), holm([record["p"] for record in results.values()])):
        result.update(p_holm=float(adjusted), alpha=ALPHA, reject=bool(adjusted < ALPHA))
    results["support"]["rate_contrast"] = support_difference(internet)
    return results
