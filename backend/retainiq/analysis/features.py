"""Predefined benchmark feature candidates. No data-dependent fitting."""

import numpy as np
import pandas as pd
from sklearn.preprocessing import FunctionTransformer

from retainiq.analysis.dataset import SERVICE, TARGET, tenure_band

# IDs, the label, demographic proxies, and cumulative charges are excluded by construction.
INPUTS = ["tenure_months", "contract", "monthly_charges", "internet_service", *SERVICE]


def engineer_features(frame):
    values = frame.loc[:, INPUTS]
    tenure = pd.to_numeric(values["tenure_months"], errors="raise")
    charge = pd.to_numeric(values["monthly_charges"], errors="raise")
    if ((~np.isfinite(tenure.dropna())).any() or (~np.isfinite(charge.dropna())).any()
            or (tenure.dropna() < 0).any() or (charge.dropna() < 0).any()):
        raise ValueError("Known tenure and monthly charges must be finite and nonnegative.")
    statuses = values[SERVICE]
    for service in SERVICE:
        allowed = {"Yes", "No"}
        if service == "multiple_lines":
            allowed.add("No phone service")
        elif service != "phone_service":
            allowed.add("No internet service")
        if not statuses[service].dropna().isin(allowed).all():
            raise ValueError(f"Invalid category in {service}")
    if not values["contract"].dropna().isin(["Month-to-month", "One year", "Two year"]).all():
        raise ValueError("Invalid contract category")
    internet = values["internet_service"]
    if not internet.dropna().isin(["No", "DSL", "Fiber optic"]).all():
        raise ValueError("Invalid internet service category")
    flags = statuses.eq("Yes").astype("Float64").mask(statuses.isna())
    internet_flag = internet.ne("No").astype("Float64").mask(internet.isna())
    # Count base internet separately from its add-ons. Missing status makes the total unknown.
    service_count = flags.sum(axis=1, min_count=len(SERVICE)) + internet_flag
    result = pd.DataFrame({
        "tenure_band": tenure_band(tenure),
        "contract_commitment": values["contract"].map({"Month-to-month": 0, "One year": 12, "Two year": 24}),
        "service_count": service_count,
        "internet_adopted": internet_flag,
        "monthly_charge_band": pd.cut(charge, [-1, 35, 70, 100, np.inf],
                                      labels=["≤35", ">35–70", ">70–100", ">100"]),
        "charge_per_adopted_service": charge / service_count.where(service_count.gt(0)),
        "contract_tenure": values["contract"].astype("string").str.cat(tenure_band(tenure).astype("string"), sep=" / "),
    })
    return result.join(flags.add_suffix("_adopted"))


def candidate_transformer():
    return FunctionTransformer(engineer_features, validate=False)


def training_feature_profile(training):
    engineered = engineer_features(training.drop(columns=[TARGET]))
    return {field: {"non_null": int(series.count()), "distinct": int(series.nunique())}
            for field, series in engineered.items()}
