"""HTTP-facing adapters for the frozen ML and BI services."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from retainiq.api.errors import ApiError
from retainiq.repositories.store import FEATURES, checked
from retainiq.schemas.platform import Filters


def safe(value):
    """Convert trusted SQL and NumPy values to JSON-safe structures."""
    import math

    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, (float, Decimal)):
        return float(value) if math.isfinite(value) else None
    if isinstance(value, (UUID, datetime)):
        return str(value)
    if isinstance(value, dict):
        return {k: safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [safe(v) for v in value]
    if hasattr(value, "item"):
        return safe(value.item())
    if type(value).__name__ in ("NAType", "NaTType"):
        return None
    return value


def require(runtime, field):
    service = getattr(runtime, field)
    if service is None:
        raise ApiError(
            503,
            f"{field}_unavailable",
            f"The configured {field} artifacts are unavailable.",
        )
    return service


def invalid(payload):
    if "error" in payload:
        raise ApiError(422, payload["error"]["code"], payload["error"]["message"])
    return payload


def validate_features(scope, features):
    from ml.inference import InputError, validate

    try:
        row, warnings = validate(features, {})
    except InputError as error:
        invalid({"error": error.payload})
    if warnings and any("unknown category" in warning for warning in warnings):
        raise ApiError(
            422, "invalid_category", "Stored records require known feature categories."
        )
    return row


def case(row):
    values = {field: safe(row[field]) for field in FEATURES}
    if values["tenure_months"] is not None:
        values["tenure_months"] = int(values["tenure_months"])
    return values


def customer_payload(row):
    return {
        "customer_ref": row["customer_ref"],
        "features": case(row),
        **{
            key: safe(row[key])
            for key in (
                "import_id",
                "observed_churn",
                "total_charges",
                "currency_code",
                "propensity",
                "risk_category",
                "value_tier",
                "segment_id",
                "exposure_proxy",
                "priority_rank",
            )
        },
    }


def assign_segments(scope, frame):
    from analytics.bi.segmentation import project

    bundle = require(scope.runtime, "segments")
    eligible = frame.dropna(subset=["tenure_months", "monthly_charges"])
    if len(eligible):
        projection = scope.runtime.work(
            "projection", project, bundle, eligible[list(FEATURES)]
        )
        frame.loc[eligible.index, "segment_id"] = projection["segment_id"].to_numpy()
    return frame


def customer_page(scope, filters):
    if scope.demo or not filters.segment_id:
        rows, _ = scope.store.customers(filters, demo=scope.demo)
        return rows
    rows = scoped_export_customers(scope, filters)
    return rows[filters.offset : filters.offset + filters.limit + 1]


def scoped_export_customers(scope, filters):
    if not filters.segment_id:
        return scope.store.customers(filters, analysis=True)[0]
    import pandas as pd

    rows, _ = scope.store.customers(
        filters.model_copy(update={"segment_id": None}), analysis=True
    )
    if not rows:
        return []
    frame = assign_segments(scope, pd.DataFrame.from_records(rows))
    return frame.loc[frame["segment_id"].eq(filters.segment_id)].to_dict("records")


def customer_row(scope, ref):
    rows, _ = scope.store.customers(
        Filters(limit=1), demo=scope.demo, customer=str(ref)
    )
    return checked(next(iter(rows), None), "customer_not_found")


def one(scope, features, explain=False):
    model = require(scope.runtime, "models")
    return invalid(scope.runtime.measure_prediction(scope.org, "inference", model.predict, features, explain))


def batch(scope, request, job_key=None):
    model = require(scope.runtime, "models")
    if request.records is not None:
        return scope.runtime.measure_prediction(
            scope.org, "batch_inference",
            model.predict_batch,
            [r.model_dump(exclude_none=True) for r in request.records],
            request.explain,
        )
    refs = list(request.customer_refs)
    rows, _ = scope.store.customers(
        Filters(), demo=scope.demo, analysis=True, references=refs
    )
    lookup = {
        alias: row for row in rows for alias in (row["customer_ref"], str(row["id"]))
    }
    items = [lookup.get(ref) for ref in refs]
    eligible = [
        {**case(row), "customer_id": row["customer_ref"]}
        for row in items
        if row is not None
    ]
    outputs = iter(
        scope.runtime.measure_prediction(
            scope.org, "batch_inference", model.predict_batch, eligible, request.explain
        )
    )
    result = []
    for row in items:
        if row is None:
            result.append(
                {
                    "error": {
                        "code": "customer_not_found",
                        "message": "This customer was not found.",
                    }
                }
            )
        else:
            value = next(outputs)
            if request.persist and "error" not in value:
                value = scope.store.save_prediction(
                    row, f"batch:{job_key}", value, scope.actor
                )
            result.append(value)
    return result


def frame_for(scope, filters, *, segments=False):
    import pandas as pd

    source_filters = (
        filters if scope.demo else filters.model_copy(update={"segment_id": None})
    )
    rows, cohort = scope.store.customers(source_filters, demo=scope.demo, analysis=True)
    columns = [
        "customer_ref",
        "import_id",
        *FEATURES,
        "total_charges",
        "currency_code",
        "observed_churn",
        "propensity",
        "risk_category",
        "value_tier",
        "segment_id",
        "segment_name",
        "exposure_proxy",
        "priority_rank",
        "quadrant",
    ]
    frame = pd.DataFrame.from_records(rows, columns=columns)
    for col in (
        "monthly_charges",
        "total_charges",
        "tenure_months",
        "propensity",
        "exposure_proxy",
        "priority_rank",
    ):
        frame[col] = pd.to_numeric(frame[col], errors="raise")
    frame["observed_churn"] = frame["observed_churn"].astype("boolean")
    frame["risk_category"] = frame["risk_category"].fillna("unknown")
    frame["value_tier"] = frame["value_tier"].fillna("unknown")
    if not scope.demo and (filters.segment_id or segments):
        frame = assign_segments(scope, frame)
        cohort = {
            **(cohort or {}),
            "segmentation_version": scope.runtime.settings.segmentation_version,
        }
        if filters.segment_id:
            frame = frame.loc[frame["segment_id"].eq(filters.segment_id)]
    return frame, cohort


def envelope(scope, cohort, metrics, groups=None):
    cohort = cohort or {}
    return safe(
        {
            "metric_scope": "snapshot_benchmark_indicators",
            "unit": "source_charge_units",
            "currency_code": None,
            "history": "unavailable_no_genuine_timestamps",
            "import_id": cohort.get("import_id"),
            "run_id": cohort.get("run_id"),
            "demo": scope.demo,
            "model_version": cohort.get("model_version"),
            "segmentation_version": cohort.get("segmentation_version"),
            "metrics": metrics,
            "groups": groups or [],
        }
    )


def analytics(scope, filters, kind, *, snapshot=None):
    from analytics.bi.business import concentration, grouped, metrics, risk_value
    from retainiq.data.pipeline import INTERNET_ADDONS

    frame, cohort = snapshot if snapshot is not None else frame_for(
        scope, filters, segments=kind in {"segments", "exposure-by-segment"}
    )
    totals = metrics(frame)
    groupfields = {
        "risk-distribution": "risk_category",
        "customer-value": "value_tier",
        "contracts": "contract",
        "segments": "segment_id",
        "exposure-by-segment": "segment_id",
        "exposure-by-risk": "risk_category",
    }
    groups = grouped(frame, groupfields[kind]) if kind in groupfields else []
    if kind == "service-adoption":
        groups = [
            {
                "service": name,
                "adopted": int(frame[name].eq("Yes").sum()),
                "known": int(frame[name].count()),
            }
            for name in ("phone_service", *INTERNET_ADDONS)
        ]
    if kind == "segments":
        for group in groups:
            selected = frame.loc[frame["segment_id"].astype(str).eq(group["group"])]
            if not selected.empty:
                names = selected["segment_name"].dropna()
                group["segment_name"] = (
                    str(names.iloc[0]) if len(names) else group["group"]
                )
                group["proportion"] = len(selected) / len(frame)
                group["risk_distribution"] = (
                    selected["risk_category"].value_counts().to_dict()
                )
                group["mean_tenure"] = selected["tenure_months"].mean()
                group["median_tenure"] = selected["tenure_months"].median()
                group["contract_distribution"] = {
                    str(k): int(v)
                    for k, v in selected["contract"].value_counts().items()
                }
    if kind == "risk-value-matrix":
        limits = (cohort or {}).get("config") or {}
        limits = limits.get("thresholds")
        if limits:
            _, groups = risk_value(frame, limits["risk"], limits["value"])
            totals["thresholds"] = limits
        else:
            totals["matrix_status"] = "unavailable_no_cohort_thresholds"
    if kind == "concentration":
        totals.update(concentration(frame))
    if kind == "top-exposure-customers":
        groups = safe(
            frame.dropna(subset=["exposure_proxy"])
            .sort_values(["exposure_proxy", "customer_ref"], ascending=[False, True])[
                ["customer_ref", "propensity", "exposure_proxy", "risk_category"]
            ]
            .iloc[filters.offset : filters.offset + filters.limit]
            .to_dict("records")
        )
    if kind == "insights":
        groups = grouped(frame, "contract")
        groups = [
            {
                "comparison": "contract_snapshot",
                "contract": row["group"],
                "customers": row["customers"],
                "observed_churn_proportion": row["observed_churn_proportion"],
                "interpretation": "Descriptive comparison. No causal or time-specific claim.",
            }
            for row in groups
        ]
    return envelope(scope, cohort, totals, groups)


def customer360(scope, ref, explain):
    from analytics.bi.customer import recommendation

    row = customer_row(scope, ref)
    cohort = scope.store.cohort(scope.demo) or {}
    segmentation_version = cohort.get("segmentation_version")
    if (
        not scope.demo
        and scope.runtime.segments
        and row["tenure_months"] is not None
        and row["monthly_charges"] is not None
    ):
        import pandas as pd

        segment = assign_segments(scope, pd.DataFrame([row])).iloc[0]["segment_id"]
        row["segment_id"] = segment
        segmentation_version = scope.runtime.settings.segmentation_version
    saved = (
        next(iter(scope.store.predictions(prediction=row["prediction_id"])), None)
        if row["prediction_id"]
        else None
    )
    prediction = saved
    warnings = []
    if explain:
        prediction = one(scope, {**case(row), "customer_id": row["customer_ref"]}, True)
        warnings = prediction["warnings"]
    elif prediction is None and row["propensity"] is not None:
        prediction = {
            "churn_probability": float(row["propensity"]),
            "risk_category": row["risk_category"],
            "explanation": None,
        }
    guidance = None
    if (
        prediction
        and row["tenure_months"] is not None
        and row["monthly_charges"] is not None
    ):
        guidance = recommendation(row, prediction)
    return {
        "customer": customer_payload(row),
        "model_version": scope.runtime.settings.model_version if prediction else None,
        "segmentation_version": segmentation_version,
        "latest_prediction": saved,
        "demo": scope.demo,
        "explanation": prediction.get("explanation") if prediction else None,
        "recommendation": guidance,
        "unavailable": [
            "activity_history",
            "support_tickets",
            "currency",
            "prediction_horizon",
        ],
        "warnings": warnings
        + (
            ["Total listed charges unavailable."]
            if row["total_charges"] is None
            else []
        ),
    }


def scenario(scope, request):
    from analytics.bi.business import customer_value, exposure
    from analytics.bi.contracts import Scenario

    model = require(scope.runtime, "models")
    inputs = (
        case(customer_row(scope, request.customer_ref))
        if request.customer_ref
        else request.features.model_dump()
    )
    changes = request.changes.model_dump(exclude_unset=True)
    output = invalid(
        scope.runtime.work("scenario", model.simulate, inputs, changes, request.explain)
    )
    before, after = output["original"], output["modified"]
    original_charge, modified_charge = (
        inputs.get("monthly_charges"),
        changes.get("monthly_charges", inputs.get("monthly_charges")),
    )
    raw_old = (before["explanation"] or {}).get("all_contributions", {})
    raw_new = (after["explanation"] or {}).get("all_contributions", {})
    financial = None
    if request.financial_assumptions is not None:
        try:
            plan = Scenario(
                **request.financial_assumptions.model_dump(exclude={"filters"})
            )
        except ValueError:
            raise ApiError(
                422, "invalid_budget", "Use valid cost and budget precision."
            ) from None
        financial = {
            "original_contribution": customer_value(original_charge, plan)
            if original_charge is not None
            else None,
            "modified_contribution": customer_value(modified_charge, plan)
            if modified_charge is not None
            else None,
            "assumptions": request.financial_assumptions.model_dump(
                exclude={"filters"}
            ),
            "scope": "assumptions_only",
        }
    return {
        **output,
        "original_exposure_proxy": exposure(
            before["churn_probability"], original_charge
        ),
        "modified_exposure_proxy": exposure(
            after["churn_probability"], modified_charge
        ),
        "contribution_deltas": {k: raw_new[k] - raw_old[k] for k in raw_old},
        "financial_scenario": financial,
        "applied_modifications": changes,
    }


def map_result(scope, filters, points, ref=None):
    import pandas as pd
    from analytics.bi.segmentation import project

    bundle = require(scope.runtime, "segments")
    if ref:
        found = customer_row(scope, ref)
        frame = pd.DataFrame([found])
        cohort = scope.store.cohort(scope.demo)
    else:
        query = (
            filters if scope.demo else filters.model_copy(update={"segment_id": None})
        )
        frame, cohort = frame_for(scope, query)
    limit = scope.runtime.settings.segmentation_version
    frame = frame.dropna(subset=["tenure_months", "monthly_charges"])
    coordinates = (
        scope.runtime.work("projection", project, bundle, frame[list(FEATURES)])
        if len(frame)
        else None
    )
    if coordinates is not None:
        for name in ("pc1", "pc2", "pc3"):
            frame[name] = coordinates[name]
        frame["segment_id"] = frame["segment_id"].fillna(coordinates["segment_id"])
    else:
        for name in ("pc1", "pc2", "pc3"):
            frame[name] = pd.Series(dtype=float)
    if not scope.demo and filters.segment_id:
        frame = frame.loc[frame["segment_id"].eq(filters.segment_id)]
    colors = (
        "#087e76",
        "#a63d2e",
        "#315ea8",
        "#8a6620",
        "#694b9a",
        "#397039",
        "#97435b",
        "#457483",
        "#b35a11",
        "#624d47",
    )
    segments = []
    for name, group in frame.groupby("segment_id"):
        xyz = group[["pc1", "pc2", "pc3"]]
        center = xyz.mean()
        label = group["segment_name"].dropna()
        segments.append(
            {
                "segment_id": name,
                "segment_name": label.iloc[0] if len(label) else name,
                "customers": len(group),
                "color": colors[(int(name[1:]) - 1) % len(colors)],
                "centroid": center.to_dict(),
                "radius_p90_projection": (
                    (xyz - center).pow(2).sum(axis=1) ** 0.5
                ).quantile(0.9),
            }
        )
    order = frame.sort_values("customer_ref").copy()
    order["_position"] = order.groupby("segment_id").cumcount()
    selected = order.sort_values(["_position", "segment_id"]).head(points)
    fields = [
        "customer_ref",
        "pc1",
        "pc2",
        "pc3",
        "segment_id",
        "risk_category",
        "propensity",
        "value_tier",
        "monthly_charges",
        "tenure_months",
        "contract",
        "internet_service",
    ]
    return safe(
        {
            "schema_version": "1.0",
            "demo": scope.demo,
            "total": len(frame),
            "sample_count": len(selected),
            "segmentation_version": limit,
            "explained_variance_ratio": bundle["pca"]
            .explained_variance_ratio_[:3]
            .tolist(),
            "points": selected[fields].to_dict("records"),
            "segments": segments,
            "coordinate_ranges": {
                k: [frame[k].min(), frame[k].max()] for k in ("pc1", "pc2", "pc3")
            },
        }
    )


def optimize(scope, request):
    from analytics.bi.business import budget_plan
    from analytics.bi.contracts import Scenario

    frame, cohort = frame_for(scope, request.filters)
    try:
        settings = Scenario(**request.model_dump(exclude={"filters"}))
    except ValueError:
        raise ApiError(
            422, "invalid_budget", "Use valid cost and budget precision."
        ) from None
    plan = budget_plan(frame, settings)
    scope_metrics = envelope(scope, cohort, plan)
    return scope_metrics
