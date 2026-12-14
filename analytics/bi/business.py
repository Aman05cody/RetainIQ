"""Shared financial definitions, portfolio metrics, ranking and constrained scenarios."""

from dataclasses import asdict
from decimal import Decimal
from math import isfinite

import numpy as np

from analytics.bi.contracts import Filters, PriorityMode, Scenario
from retainiq.analysis.dataset import TARGET
from retainiq.analysis.explore import financials

VALUE_NAMES = ["low", "standard", "high", "premium"]
SCOPE = "benchmark_propensity_weighted_recorded_monthly_charges"


def select(frame, filters=Filters()):
    scoped = frame
    for field, values in (("segment_id", filters.segment), ("risk_category", filters.risk), ("contract", filters.contract),
                          ("value_tier", filters.value), ("internet_service", filters.internet)):
        if values:
            scoped = scoped.loc[scoped[field].isin(values)]
    scoped = scoped.loc[scoped["tenure_months"].ge(filters.min_tenure)]
    return scoped if filters.max_tenure is None else scoped.loc[scoped["tenure_months"].le(filters.max_tenure)]


def value_tiers(charges, quantiles=(.25, .60, .85), boundaries=None):
    if len(quantiles) != 3 or any(not 0 < x < 1 for x in quantiles) or sorted(set(quantiles)) != list(quantiles):
        raise ValueError("Supply three increasing value quantiles in (0, 1).")
    known = charges.dropna()
    if not np.isfinite(known).all() or known.lt(0).any():
        raise ValueError("Recorded charges must be finite and nonnegative when known.")
    if known.empty and boundaries is None:
        raise ValueError("Value thresholds require observed charges.")
    cuts = [float(x) for x in (known.quantile(list(quantiles)) if boundaries is None else boundaries)]
    if len(cuts) != 3 or cuts != sorted(cuts) or any(not isfinite(x) or x < 0 for x in cuts):
        raise ValueError("Provide three ordered nonnegative value boundaries.")
    bucket = np.asarray(VALUE_NAMES)[np.searchsorted(cuts, charges.fillna(0), side="right")]
    return charges.map(lambda _: "unknown").where(charges.isna(), bucket), cuts


def exposure(propensity, charge):
    if not isfinite(propensity) or not 0 <= propensity <= 1:
        raise ValueError("Benchmark propensity must be in [0, 1].")
    if charge is not None and (not isfinite(charge) or charge < 0):
        raise ValueError("Recorded charges must be finite and nonnegative when known.")
    return None if charge is None else float(propensity*charge)


def ratio(numerator, denominator):
    return float(numerator/denominator) if denominator else None


def metrics(frame):
    labeled = frame[TARGET].dropna()
    charges = frame["monthly_charges"].dropna().astype(float)
    amounts = (charges*100).round().astype("int64")
    risk = frame["risk_category"].value_counts()
    value = frame["value_tier"].value_counts()
    cumulative = frame["total_charges"].dropna().astype(float) if "total_charges" in frame else charges.iloc[:0]
    priority = frame["priority_band"].value_counts().to_dict() if "priority_band" in frame else {}
    return {
        "customers": len(frame), "label_count": len(labeled), "observed_churned": int(labeled.sum()),
        "observed_retained_proxy": int(len(labeled)-labeled.sum()), "observed_churn_proportion": ratio(labeled.sum(), len(labeled)),
        "charges_count": len(charges), "charges_total": int(amounts.sum())/100,
        "charges_mean": ratio(amounts.sum(), 100*len(charges)), "charges_median": float(charges.median()) if len(charges) else None,
        "cumulative_charges_count": len(cumulative),
        "cumulative_charges_total": int((cumulative*100).round().astype("int64").sum())/100,
        "exposure_proxy": float(frame["exposure_proxy"].sum()), "exposure_count": int(frame["exposure_proxy"].count()),
        "propensity_mean": ratio(frame["propensity"].sum(), frame["propensity"].count()),
        "risk_distribution": {str(k): int(v) for k,v in risk.items()}, "value_distribution": {str(k): int(v) for k,v in value.items()},
        "priority_distribution": {str(k): int(v) for k,v in priority.items()},
        "high_risk_count": int(frame["risk_category"].isin(["high", "critical"]).sum()),
        "high_value_count": int(frame["value_tier"].isin(["high", "premium"]).sum()),
        "currency_code": None, "unit": "source_charge_units", "exposure_scope": SCOPE,
    }


def grouped(frame, by):
    return [{"group": str(name), **metrics(group)} for name, group in frame.groupby(by, dropna=False, observed=True)]


def risk_value(frame, risk_limit, value_limit):
    if not isfinite(risk_limit) or not 0 <= risk_limit <= 1 or not isfinite(value_limit) or value_limit < 0:
        raise ValueError("Risk threshold must be in [0, 1] and value threshold must be nonnegative.")
    known = frame["propensity"].notna() & frame["monthly_charges"].notna()
    risk = np.where(frame["propensity"].ge(risk_limit), "high", "low")
    value = np.where(frame["monthly_charges"].ge(value_limit), "high", "low")
    quadrants = np.where(known, np.char.add(np.char.add(np.char.add(value, "_value_"), risk), "_risk"), "unknown")
    labels = ["high_value_high_risk", "high_value_low_risk", "low_value_high_risk", "low_value_low_risk", "unknown"]
    result = [{"quadrant": name, **metrics(frame.loc[quadrants == name])} for name in labels]
    return quadrants, result


def rank(frame, mode: PriorityMode = "exposure", capacity: int | None = None, filters=Filters()):
    scoped = select(frame, filters).dropna(subset=["propensity", "monthly_charges"]).copy()
    if capacity is not None and (type(capacity) is not int or capacity < 0):
        raise ValueError("Capacity must be a nonnegative integer.")
    explanations = {
        "propensity": "Highest benchmark propensity first.",
        "exposure": "Highest propensity-weighted listed monthly charge first.",
        "protect": "High or premium value tiers first, then benchmark propensity within the tier group.",
        "balanced": "Equal-weight average of propensity and charge percentile ranks in the filtered cohort.",
        "capacity": "Exposure ranking limited by the configured contact count.",
    }
    if mode not in explanations or mode == "capacity" and capacity is None:
        raise ValueError("Unknown priority mode or missing contact capacity.")
    if mode in ("exposure", "capacity"):
        scores = scoped["exposure_proxy"]
    elif mode == "propensity":
        scores = scoped["propensity"]
    elif mode == "protect":
        scores = scoped["value_tier"].isin(["high", "premium"]).astype(int) + scoped["propensity"]
    else:
        scores = (scoped["propensity"].rank(pct=True)+scoped["monthly_charges"].rank(pct=True))/2
    scoped["priority_score"] = scores
    scoped = scoped.sort_values(["priority_score", "customer_ref"], ascending=[False, True])
    if capacity is not None:
        scoped = scoped.head(capacity)
    scoped["priority_rank"] = np.arange(1, len(scoped)+1)
    scoped["priority_mode"] = mode
    scoped["ranking_reason"] = explanations[mode]
    scoped["ranking_scope"] = "heuristic review queue; intervention effect unknown"
    return scoped


def scenario_factor(settings):
    return settings.margin * sum(settings.monthly_survival**(month-1)/(1+settings.monthly_discount)**month
                                 for month in range(1, settings.months+1))


def customer_value(charge, settings):
    if not isfinite(charge) or charge < 0:
        raise ValueError("Scenario value requires a finite nonnegative charge.")
    return float(charge * scenario_factor(settings))


def budget_plan(frame, settings=Scenario(), filters=Filters()):
    cohort = select(frame, filters)
    if settings.retained_proxy_only:
        cohort = cohort.loc[cohort[TARGET].eq(False).fillna(False)]
    cohort = cohort.loc[cohort["propensity"].ge(settings.min_propensity) & cohort["exposure_proxy"].notna()].copy()
    cohort["scenario_retained_value"] = cohort["exposure_proxy"] * scenario_factor(settings) * settings.effectiveness
    choices = cohort.loc[cohort["scenario_retained_value"].gt(settings.cost)].sort_values(
        ["scenario_retained_value", "customer_ref"], ascending=[False, True])
    budget, price = Decimal(str(settings.budget)), Decimal(str(settings.cost))
    affordable = int(budget//price) if price else settings.capacity
    chosen = choices.head(min(settings.capacity, affordable))
    spent = float(price*len(chosen))
    benefit = float(chosen["scenario_retained_value"].sum())
    return {
        "scope": "assumption_only_constant_cost_scenario", "assumptions": asdict(settings), "filters": asdict(filters),
        "eligible": len(cohort), "positive_net_candidates": len(choices), "selected": len(chosen),
        "spent": spent, "retained_value": benefit, "net_benefit": benefit-spent, "roi": ratio(benefit-spent, spent),
        "budget_utilization": ratio(spent, settings.budget), "capacity_utilization": ratio(len(chosen), settings.capacity),
        "selected_refs": chosen["customer_ref"].tolist(),
        "limitations": "Illustrative propensity-weighted scenario. Effectiveness and survival are assumed, and horizon is not validated.",
    }


def concentration(frame):
    values = frame["exposure_proxy"].dropna().sort_values(ascending=False)
    count = int(np.ceil(.20*len(values)))
    return {"top_fifth_charge_share": financials(frame)["top_20pct_charge_share"] if frame["monthly_charges"].count() else None,
            "top_fifth_exposure_share": ratio(values.iloc[:count].sum(), values.sum()),
            "exposure_quantiles": {str(q):float(x) for q,x in values.quantile([0,.25,.5,.75,.9,1]).items()} if len(values) else {}}
