"""Descriptive analytics for the explicitly full-benchmark reporting track."""

import math

import numpy as np
import pandas as pd

from retainiq.analysis.dataset import KEY, NUMERIC, SEGMENTS, TARGET, prepare_context
from retainiq.analysis.statistics import categorical_test
from retainiq.data.pipeline import COLUMNS, INTERNET_ADDONS


def group_rates(data, columns):
    return (data.groupby(columns, observed=True, dropna=False)[TARGET]
            .agg(customers="size", labeled="count", churned="sum", proportion="mean")
            .reset_index())


def financials(data):
    amounts = data["monthly_charges"].dropna()
    if amounts.empty or not np.isfinite(amounts).all() or amounts.lt(0).any():
        raise ValueError("Financial analysis requires nonnegative finite charges.")
    cents = (amounts * 100).round().astype("int64")
    ranked = cents.sort_values(ascending=False, kind="stable")
    top_size = math.ceil(len(ranked) * .20)
    total = int(ranked.sum())
    top = int(ranked.iloc[:top_size].sum())
    churn = cents.loc[data.loc[cents.index, TARGET].fillna(False)]
    return {
        "charge_rows": len(cents), "total_charge_units": total / 100,
        "mean_charge_units": total / (100 * len(cents)), "median_charge_units": float(cents.median()) / 100,
        "churn_associated_charge_units": int(churn.sum()) / 100, "top_20pct_customers": top_size,
        "top_20pct_charge_share": top / total if total else None,
        "churn_associated_charge_share": int(churn.sum()) / total if total else None,
    }


def charge_groups(data, columns):
    result = data.assign(
        churn_charge=data["monthly_charges"].where(data[TARGET].fillna(False)),
        charge_cents=(data["monthly_charges"] * 100).round().astype("Int64"),
    ).groupby(columns, observed=True, dropna=False).agg(
        customers=(TARGET, "size"), total_charge_cents=("charge_cents", "sum"),
        mean_charge_units=("monthly_charges", "mean"), median_charge_units=("monthly_charges", "median"),
        churn_associated_charge_units=("churn_charge", "sum"),
    ).reset_index()
    result["total_charge_units"] = result.pop("total_charge_cents") / 100
    result["churn_associated_charge_units"] = result["churn_associated_charge_units"].round(2)
    return result


def quality_profile(data):
    outliers = {}
    for name in NUMERIC:
        values = data[name].dropna()
        q1, q3 = values.quantile([.25, .75])
        iqr = q3 - q1
        std = values.std()
        outliers[name] = {
            "p25": float(q1), "p75": float(q3), "iqr": float(iqr),
            "iqr_flags": int(((values < q1 - 1.5 * iqr) | (values > q3 + 1.5 * iqr)).sum()),
            "z_gt_3_flags": int(((values - values.mean()).abs() > 3 * std).sum()),
            "skew": float(values.skew()), "excess_kurtosis": float(values.kurt()),
        }
    phone = data["phone_service"].eq("No") != data["multiple_lines"].eq("No phone service")
    invalid = phone.copy()
    for addon in INTERNET_ADDONS:
        invalid |= data["internet_service"].eq("No") != data[addon].eq("No internet service")
    return {
        "missing": {str(k): int(v) for k, v in data.isna().sum().items()},
        "missing_patterns": data[NUMERIC].isna().value_counts().rename("customers").reset_index().to_dict("records"),
        "missing_total_at_zero_tenure": int((data["total_charges"].isna() & data["tenure_months"].eq(0)).sum()),
        "duplicate_keys": int(data[KEY].duplicated().sum()),
        "duplicate_payloads": int(data.drop(columns="source_row").duplicated().sum()),
        "invalid_service_combinations": int(invalid.sum()),
        "unrecognized_categories": {
            field["name"]: int((~data[field["name"]].isin(field["values"]) & data[field["name"]].notna()).sum())
            for field in COLUMNS
            if field["type"] == "category"
        },
        "rare_categories_lt_1pct": {
            column: {str(label): int(count) for label, count in data[column].value_counts().items()
                     if count < .01 * len(data)} for column in SEGMENTS
        },
        "numeric_diagnostics": outliers,
    }


def describe(data):
    frame = prepare_context(data)
    frame["charge_band"] = pd.cut(frame["monthly_charges"], [-1, 35, 70, 100, np.inf],
                                  labels=["≤35", ">35–70", ">70–100", ">100"])
    top = frame.sort_values(["monthly_charges", KEY], ascending=[False, True]).head(math.ceil(len(frame) * .2))
    numeric = frame[NUMERIC].describe().T
    numeric["variance"] = frame[NUMERIC].var()
    numeric["mode_first"] = frame[NUMERIC].mode().iloc[0]
    outcomes = frame[TARGET].value_counts()
    groups = {column: group_rates(frame, column).to_dict("records")
              for column in [*SEGMENTS, "tenure_band", "charge_band"]}
    service = frame.loc[frame["internet_service"].ne("No")]
    interactions = {
        "contract_tenure": group_rates(frame, ["contract", "tenure_band"]).to_dict("records"),
        "support_charge": group_rates(service, ["tech_support", "charge_band"]).to_dict("records"),
    }
    profiles = group_rates(frame, ["contract", "tenure_band", "internet_service"])
    profiles = profiles.loc[profiles["customers"].ge(100)].sort_values("proportion", ascending=False)
    return {
        "customers": len(frame), "columns": len(data.columns) - 1, "churned": int(outcomes.get(True, 0)),
        "retained_proxy": int(outcomes.get(False, 0)), "observed_churn": float(frame[TARGET].mean()),
        "numeric": numeric.to_dict("index"),
        "schema_profile": {field: {"dtype": str(data[field].dtype), "cardinality": int(data[field].nunique())}
                           for field in data},
        "pearson": frame[NUMERIC].corr(method="pearson").to_dict(),
        "spearman": frame[NUMERIC].corr(method="spearman").to_dict(),
        "categorical_associations": {col: categorical_test(frame, col)["effect"]
                                    for col in ("contract", "internet_service", "payment_method")},
        "groups": groups, "interactions": interactions, "profiles": profiles.to_dict("records"),
        "finance": financials(frame),
        "finance_groups": {column: charge_groups(frame, column).to_dict("records")
                           for column in ("contract", "tenure_band", "internet_service", "payment_method")},
        "high_charge_profile": {"customers": len(top), "churn_proportion": float(top[TARGET].mean()),
                                "median_tenure": float(top["tenure_months"].median()),
                                "contracts": {str(k): int(v) for k, v in top["contract"].value_counts().items()}},
    }
