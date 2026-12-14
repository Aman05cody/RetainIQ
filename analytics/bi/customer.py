"""Scoped Customer 360, evidence-based recommendations, and what-if contracts."""

import pandas as pd

from analytics.bi.business import exposure, select
from analytics.bi.contracts import Customer360Record, Filters, LookupErrorResult, MapPoint, Recommendation
from retainiq.analysis.dataset import TARGET
from retainiq.analysis.features import INPUTS
from retainiq.data.pipeline import INTERNET_ADDONS


def recommendation(row, prediction) -> Recommendation:
    why = prediction.get("explanation") or {}
    positive = why.get("positive", [])
    drivers = {item["feature"] for item in positive}
    if row["internet_service"] in ("DSL", "Fiber optic") and row["tech_support"] == "No" and (
        drivers & {"tech_support", "tech_support_adopted", "internet_service"}
    ):
        action, reason = "Review eligibility and access to technical support", "Internet service is present and the snapshot lists no technical support."
        support = {"internet_service": row["internet_service"], "tech_support": row["tech_support"]}
    elif row["contract"] == "Month-to-month" and row["tenure_months"] < 12:
        action, reason = "Review onboarding and plan fit", "The listed contract is monthly and tenure is under one year."
        support = {"contract": row["contract"], "tenure_months": int(row["tenure_months"])}
    elif row["contract"] == "Month-to-month" and prediction["risk_category"] in {"high", "critical"}:
        action, reason = "Review contract preferences and renewal options", "A high benchmark score and the listed monthly contract support a review."
        support = {"contract": row["contract"], "monthly_charges": float(row["monthly_charges"])}
    else:
        action, reason = "Verify account status and decide whether a review is warranted", "Available attributes support a manual status check."
        support = {"contract": row["contract"], "tenure_months": int(row["tenure_months"])}
    if pd.notna(row[TARGET]) and bool(row[TARGET]):
        action, reason = "Verify status before retention outreach", "The publisher labels this benchmark record as churned."
    return {"action": action, "reason": reason,
            "customer_attributes": {**support, "segment": row["segment_name"], "value_tier": row["value_tier"],
                                    "propensity": prediction["churn_probability"]},
            "explanation": {"features": positive[:3], "scale": why.get("scale")},
            "priority": "review sooner" if prediction["risk_category"] in {"high", "critical"} else "routine review",
            "assumptions": "Account state, consent and plan options require verification.",
            "limitations": "Snapshot evidence and SHAP describe model associations. No intervention effect is known.",
            "human_review_required": True}


def map_points(frame, filters=Filters(), limit=1500) -> list[MapPoint]:
    if type(limit) is not int or not 0 <= limit <= 10_000:
        raise ValueError("Map limit must be in [0, 10,000].")
    scoped = select(frame, filters)
    # Deterministic opaque reference sorting within strata; round-robin protects small cohorts.
    ordered = scoped.sort_values("customer_ref").copy()
    ordered["sample_order"] = ordered.groupby("segment_id").cumcount()
    fields = list(MapPoint.__annotations__)
    return ordered.sort_values(["sample_order", "segment_id"]).head(limit)[fields].to_dict("records")


class Customer360:
    """An already authorized import's rows. Future route adapters must enforce tenant access first."""

    def __init__(self, frame, inference, model_version, segmentation_version):
        if not frame["customer_ref"].is_unique:
            raise ValueError("Customer 360 scope must contain unique references.")
        self.rows = frame.set_index("customer_ref", drop=False)
        self.inference = inference
        self.model_version = model_version
        self.segmentation_version = segmentation_version

    @staticmethod
    def model_input(row):
        return {name: None if pd.isna(row[name]) else row[name].item() if hasattr(row[name], "item") else row[name] for name in INPUTS}

    def lookup(self, ref: str, explain: bool = True) -> Customer360Record | LookupErrorResult:
        return self.batch([ref], explain)[0]

    def batch(self, references: list[str], explain: bool = True) -> list[Customer360Record | LookupErrorResult]:
        if len(references) > (256 if explain else 10_000):
            raise ValueError("Customer 360 batch exceeds the inference limit.")
        known = [self.rows.loc[key] for key in references if key in self.rows.index]
        if known and explain:
            predictions = iter(self.inference.predict_batch([self.model_input(row) for row in known], explain=True))
        else:
            predictions = iter({"churn_probability":float(row["propensity"]), "risk_category":row["risk_category"],
                                "warnings":row["prediction_warnings"],"explanation":None} for row in known)
        result = []
        for key in references:
            if key not in self.rows.index:
                result.append({"customer_ref": key, "error": {"code":"not_found"}})
                continue
            row, prediction = self.rows.loc[key], next(predictions)
            result.append({
                "customer_ref": key, "model_version": self.model_version, "segmentation_version": self.segmentation_version,
                "profile": {"tenure_months": int(row["tenure_months"]), "segment_id": row["segment_id"],
                            "segment_name": row["segment_name"], "value_tier": row["value_tier"]},
                "subscription": {field: row[field] for field in ["contract", "phone_service", "internet_service", *INTERNET_ADDONS]},
                "financials": {"monthly_charges": float(row["monthly_charges"]),
                               "total_charges": None if pd.isna(row["total_charges"]) else float(row["total_charges"]),
                               "charge_percentile": float(row["charge_percentile"]) if "charge_percentile" in row else None,
                               "currency_code": None, "exposure_proxy": float(row["exposure_proxy"])},
                "observed_churn": bool(row[TARGET]) if pd.notna(row[TARGET]) else None,
                "propensity": prediction["churn_probability"], "risk_category": prediction["risk_category"],
                "explanation": prediction["explanation"],
                "priority": {"rank": int(row["priority_rank"]), "score": float(row["priority_score"]),
                             "reason": row["ranking_reason"]},
                "recommendation": recommendation(row, prediction),
                "unavailable": ["event_timeline", "support_ticket_history", "currency_code", "prediction_horizon"],
                "warnings": [*prediction["warnings"], *(["Total charges missing"] if pd.isna(row["total_charges"]) else [])],
            })
        return result

    def what_if(self, ref, changes):
        if ref not in self.rows.index:
            return {"customer_ref": ref, "error": {"code": "not_found"}}
        row = self.rows.loc[ref]
        case = self.inference.simulate(self.model_input(row), changes)
        if "error" in case:
            return case
        for key, charge in [("original", row["monthly_charges"]), ("modified", changes.get("monthly_charges", row["monthly_charges"]))]:
            case[key]["exposure_proxy"] = exposure(case[key]["churn_probability"], float(charge))
            case[key]["monthly_charges"] = float(charge)
        raw_old, raw_new = [case[key]["explanation"]["all_contributions"] for key in ("original", "modified")]
        case["contribution_delta_raw_scale"] = {name: raw_new[name]-raw_old[name] for name in raw_old}
        return case
