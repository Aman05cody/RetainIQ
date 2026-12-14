"""Scoped CSV/JSON reports and spreadsheet-safe text cells."""

import csv
import io
import json
from datetime import datetime, timezone

from retainiq.api.errors import ApiError
from retainiq.schemas.platform import Budget
from retainiq.services.platform import (
    analytics,
    optimize,
    customer_payload,
    safe,
    scoped_export_customers,
)


def spreadsheet_cell(value):
    if isinstance(value, str) and (
        value[:1] in (chr(9), chr(13), chr(10))
        or value.lstrip()[:1] in ("=", "+", "-", "@")
    ):
        return "'" + value
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value


VIEWS = {"analytics": "overview", "churn": "contracts", "segments": "segments", "exposure": "exposure-by-segment"}
TITLES = {
    "analytics": "Executive summary", "churn": "Customer churn", "segments": "Customer segmentation",
    "exposure": "Financial exposure", "retention": "Retention planning",
    "model": "Model evaluation", "customers": "Customer records", "predictions": "Saved predictions",
}
EXPLANATIONS = {
    "analytics": "Counts and financial amounts describe the available snapshot in source units.",
    "churn": "Observed churn equals observed churned customers divided by customers with known labels.",
    "segments": "The fitted clustering model uses cross-sectional profiles. Groups do not establish causal effects.",
    "exposure": "Exposure is the sum of listed monthly charges multiplied by available benchmark propensity.",
    "retention": "Expenditure and net benefit use the configured scenario cost and effectiveness assumptions.",
    "model": "Only measured held-out benchmark evaluation is shown. Fresh production outcomes are unavailable.",
    "customers": "One row per authorized customer in the selected scope.",
    "predictions": "Saved propensity scores are benchmark model estimates.",
}


def generate(scope, report):
    envelope = {}
    if report.kind in VIEWS:
        envelope = analytics(scope, report.filters, VIEWS[report.kind])
        rows = [envelope]
    elif report.kind == "retention":
        saved = scope.store.connection.execute(
            "select budget,capacity,cost,effect,months,min_risk from retainiq.workspace_retention_defaults where organization_id=%s",
            (scope.org,),
        ).fetchone()
        assumptions = {} if not saved else {
            "budget": float(saved["budget"]), "capacity": saved["capacity"], "cost": float(saved["cost"]),
            "effectiveness": saved["effect"] / 100, "months": saved["months"], "min_propensity": saved["min_risk"] / 100,
        }
        envelope = optimize(scope, Budget(filters=report.filters, **assumptions))
        # Reports summarize the allocation rather than exporting the modeled contact identifiers.
        envelope["metrics"].pop("selected_refs", None)
        rows = [envelope]
    elif report.kind == "model":
        result = scope.runtime.model_report
        if not result:
            raise ApiError(503, "model_unavailable", "Benchmark evaluation is unavailable.")
        envelope = {
            "model_version": scope.runtime.settings.model_version,
            "dataset_fingerprint": result["lineage"].get("dataset_sha256") or result["lineage"].get("source_sha256"),
            "metrics": result["test"],
        }
        rows = [envelope]
    elif report.kind == "predictions":
        filter_names = report.filters.model_dump(
            exclude_defaults=True, exclude={"limit", "offset", "sort", "desc"}
        )
        ids = None
        if filter_names:
            ids = [row["id"] for row in scoped_export_customers(scope, report.filters)]
        rows = safe(
            scope.store.predictions(
                limit=1001, customer_ids=ids, import_id=report.filters.import_id
            )
        )
        if len(rows) > 1000:
            raise ApiError(
                413, "export_limit", "Choose a smaller prediction-export workflow."
            )
        # Explanations can contain fine-grained proprietary attributions; export the score contract.
        for row in rows:
            row.pop("explanation", None)
    else:
        customers = scoped_export_customers(scope, report.filters)
        rows = [customer_payload(row) for row in customers]
    if report.format == "json":
        content = json.dumps(rows, ensure_ascii=False, allow_nan=False).encode()
    else:
        if report.kind == "customers":
            rows = [
                {
                    **{key: value for key, value in row.items() if key != "features"},
                    **row["features"],
                }
                for row in rows
            ]
        elif envelope:
            provenance = {
                key: value for key, value in envelope.items() if key not in {"metrics", "groups"}
            }
            context = {
                **provenance,
                "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "filters": {} if report.kind == "model" else report.filters.model_dump(exclude_defaults=True),
                "definition": EXPLANATIONS[report.kind],
            }
            rows = [{**context, **record} for record in (envelope.get("groups") or [envelope["metrics"]])]
        columns = list(dict.fromkeys(k for row in rows for k in row))
        if report.format == "pdf":
            from retainiq.services.report_pdf import export_pdf
            groups = envelope.get("groups") or []
            chart = None
            if groups:
                chart_key = "exposure_proxy" if report.kind == "exposure" else "observed_churn_proportion"
                usable = [g for g in groups if isinstance(g.get(chart_key), (int, float))][:8]
                if usable:
                    chart = (
                        [str(g["group"])[:24] for g in usable],
                        [float(g[chart_key]) for g in usable],
                        "Exposure in source units" if report.kind == "exposure" else "Observed churn proportion",
                    )
            metrics = envelope.get("metrics")
            if isinstance(metrics, dict):
                rows = [{"metric": key, "value": value} for key, value in metrics.items()]
                if groups:
                    rows += [
                        {"metric": f"{g['group']} · {key}", "value": g.get(key)}
                        for g in groups for key in ("customers", "observed_churn_proportion", "exposure_proxy")
                    ]
                columns = ["metric", "value"]
            else:
                priority = ["customer_ref", "customer_id", "tenure_months", "monthly_charges", "propensity", "risk_category", "churn_probability", "model_version"]
                columns = [name for name in priority if name in columns][:6] or columns[:6]
            content = export_pdf(TITLES[report.kind], {
                "Generated (UTC)": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "Dataset reference": envelope.get("import_id") or envelope.get("dataset_fingerprint") or report.filters.import_id or "Multiple or unavailable",
                "Model version": envelope.get("model_version") or scope.runtime.settings.model_version or "Unavailable",
                "Applied filters": "Frozen holdout" if report.kind == "model" else report.filters.model_dump_json(exclude_defaults=True),
                "Metric definition": EXPLANATIONS[report.kind],
                "Scope and limitations": "Snapshot and benchmark estimates. No future horizon or treatment effect was validated.",
            }, rows, columns, chart)
        else:
            output = io.StringIO(newline="")
            writer = csv.DictWriter(output, fieldnames=columns)
            writer.writeheader()
            writer.writerows(
                {key: spreadsheet_cell(value) for key, value in row.items()} for row in rows
            )
            content = output.getvalue().encode("utf-8-sig")
    if len(content) > 8_000_000:
        raise ApiError(413, "export_limit", "Narrow the report scope.")
    row = scope.store.connection.execute(
        """
        insert into retainiq.api_reports(organization_id,actor,kind,format,content)
        values(%s,%s,%s,%s,%s) returning id
    """,
        (scope.org, scope.actor, report.kind, report.format, content),
    ).fetchone()
    return {"report_id": str(row["id"]), "rows": len(rows)}
