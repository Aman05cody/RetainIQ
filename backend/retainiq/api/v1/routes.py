"""A shared read/compute contract and a private mutation surface."""

import base64
import json
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Body,
    Depends,
    Header,
    Path as RoutePath,
    Query,
    Response,
)
from fastapi.responses import JSONResponse

from retainiq.api.errors import ApiError, ErrorResponse
from retainiq.dependencies.auth import Scope, get_scope, mark_demo
from retainiq.repositories.store import checked
from retainiq.schemas import platform as types
from retainiq.services import ingestion, platform as svc

ERRORS = {
    status: {"model": ErrorResponse}
    for status in (400, 401, 403, 404, 409, 413, 422, 429, 503)
}
read = APIRouter(responses=ERRORS)
private = APIRouter(responses=ERRORS)
ScopeDep = Annotated[Scope, Depends(get_scope, scope="function")]
Filters = Annotated[types.Filters, Query()]
Ref = types.Ref
SegmentID = Annotated[str, RoutePath(pattern=r"^S[0-9]{2}$")]
Idempotency = Annotated[
    str | None, Header(alias="Idempotency-Key", pattern=r"^[A-Za-z0-9._:\-]{1,96}$")
]
CSV = Annotated[bytes, Body(media_type="text/csv")]


def key_required(key):
    if not key:
        raise ApiError(
            400, "idempotency_required", "Supply an Idempotency-Key for this operation."
        )
    return key


def queued(scope, kind, key, payload):
    scope.writable()
    if not getattr(scope.runtime, "worker_alive", False):
        raise ApiError(
            503, "worker_unavailable", "The background job worker is unavailable."
        )
    return scope.store.enqueue(scope.actor, kind, key_required(key), payload)


@read.get("/customers", response_model=types.CustomerPage, tags=["Customers"])
def customers(scope: ScopeDep, filters: Filters):
    rows = svc.customer_page(scope, filters)
    return {
        "items": [svc.customer_payload(r) for r in rows[: filters.limit]],
        "limit": filters.limit,
        "offset": filters.offset,
        "next_offset": filters.offset + filters.limit
        if len(rows) > filters.limit
        else None,
        "demo": scope.demo,
    }


@read.get("/customers/{customer_id}", response_model=types.Customer, tags=["Customers"])
def customer(customer_id: Ref, scope: ScopeDep):
    return svc.customer_payload(svc.customer_row(scope, customer_id))


@private.post(
    "/customers", status_code=201, response_model=types.Customer, tags=["Customers"]
)
def create_customer(body: types.CustomerCreate, scope: ScopeDep, response: Response):
    scope.writable()
    customer_id = scope.store.save_customer(
        body.source_key,
        svc.validate_features(scope, body.features.model_dump()),
        scope.actor,
    )
    response.headers["Location"] = f"/api/v1/customers/{customer_id}"
    return svc.customer_payload(svc.customer_row(scope, customer_id))


@private.patch(
    "/customers/{customer_id}", response_model=types.Customer, tags=["Customers"]
)
def patch_customer(customer_id: UUID, body: types.Features, scope: ScopeDep):
    scope.writable()
    if not body.model_fields_set:
        raise ApiError(422, "empty_patch", "Supply one or more fields to update.")
    original = scope.store.lock_customer(customer_id)["features"]
    values = {**original, **body.model_dump(exclude_unset=True)}
    scope.store.update_customer(
        customer_id, svc.validate_features(scope, values), scope.actor
    )
    return svc.customer_payload(svc.customer_row(scope, customer_id))


@private.delete("/customers/{customer_id}", status_code=204, tags=["Customers"])
def delete_customer(customer_id: UUID, scope: ScopeDep):
    scope.writable(admin=True)
    scope.store.archive(customer_id, scope.actor)
    return Response(status_code=204)


@read.get(
    "/customers/{customer_id}/360",
    response_model=types.Customer360Response,
    tags=["Customers"],
)
def customer360(customer_id: Ref, scope: ScopeDep, explain: bool = False):
    return svc.customer360(scope, customer_id, explain)


@read.get(
    "/customers/{customer_id}/recommendations",
    response_model=types.Customer360Response,
    tags=["Retention"],
)
def recommendations(customer_id: Ref, scope: ScopeDep, explain: bool = True):
    return svc.customer360(scope, customer_id, explain)


@read.get(
    "/customers/{customer_id}/explanation",
    response_model=types.Prediction,
    tags=["Explainability"],
)
def customer_explanation(customer_id: Ref, scope: ScopeDep):
    row = svc.customer_row(scope, customer_id)
    return svc.one(scope, {**svc.case(row), "customer_id": row["customer_ref"]}, True)


@private.get("/me", response_model=dict, tags=["Workspace"])
def profile(scope: ScopeDep):
    return svc.safe(scope.store.membership(scope.actor))


@private.get("/admin/metrics", response_model=dict[str, float], tags=["Workspace"])
def operational_metrics(scope: ScopeDep):
    scope.writable(admin=True)
    return {
        name: value for name, value in scope.runtime.prediction_activity(scope.org).items()
        if value is not None
    }


@private.get("/datasets", response_model=list[dict], tags=["Datasets"])
def datasets(
    scope: ScopeDep,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0, le=10_000),
):
    return svc.safe(scope.store.datasets(limit=limit, offset=offset))


@private.post(
    "/datasets/validate",
    response_model=dict,
    tags=["Datasets"],
    description="Validate UTF-8 IBM-compatible CSV bytes. Returns counts and reason codes, without storing the upload.",
)
def validate_dataset(body: CSV, scope: ScopeDep):
    scope.writable()
    _, report = scope.runtime.work("csv_validate", ingestion.process, body)
    return report


@private.post(
    "/datasets/import", status_code=202, response_model=types.Job, tags=["Datasets"]
)
def import_dataset(body: CSV, scope: ScopeDep, key: Idempotency = None):
    if len(body) > ingestion.MAX_BYTES:
        raise ApiError(413, "file_too_large", "The CSV limit is 2 MB.")
    return queued(scope, "import", key, {"csv": base64.b64encode(body).decode("ascii")})


def dataset_row(scope, resource):
    return checked(next(iter(scope.store.datasets(resource)), None))


@private.get("/datasets/{dataset_id}", response_model=dict, tags=["Datasets"])
def dataset(dataset_id: UUID, scope: ScopeDep):
    return svc.safe(dataset_row(scope, dataset_id))


@private.get("/datasets/{dataset_id}/schema", response_model=dict, tags=["Datasets"])
def dataset_schema(dataset_id: UUID, scope: ScopeDep):
    dataset_row(scope, dataset_id)
    schema = Path(__file__).resolve().parents[2] / "data" / "telco.schema.json"
    value = json.loads(schema.read_text(encoding="utf-8"))
    return {
        "schema_version": value["version"],
        "columns": value["columns"],
        "upload_contract": "exact ordered CSV header",
    }


@private.get("/datasets/{dataset_id}/quality", response_model=dict, tags=["Datasets"])
@private.get(
    "/datasets/{dataset_id}/import-report", response_model=dict, tags=["Datasets"]
)
def dataset_quality(dataset_id: UUID, scope: ScopeDep):
    row = dataset_row(scope, dataset_id)
    if row["quality"] is None:
        return {
            "status": "source_report_not_persisted",
            "source_rows": row["source_rows"],
            "accepted_rows": row["accepted_rows"],
            "rejected_rows": row["rejected_rows"],
        }
    return row["quality"]


@read.post("/predictions/single", response_model=types.Prediction, tags=["Predictions"])
def single(body: types.Single, scope: ScopeDep):
    """Score an illustrative feature record on the configured benchmark artifact."""
    return svc.one(scope, body.features.model_dump(exclude_none=True), body.explain)


@read.post(
    "/predictions/explain", response_model=types.Prediction, tags=["Explainability"]
)
def explain(body: types.Single, scope: ScopeDep):
    return svc.one(scope, body.features.model_dump(exclude_none=True), True)


@read.post(
    "/predictions/batch",
    response_model=types.Predictions,
    responses={202: {"model": types.Job}},
    tags=["Predictions"],
)
def batch(body: types.Batch, scope: ScopeDep, key: Idempotency = None):
    count = len(body.records or body.customer_refs)
    if scope.demo and (count > 8 or body.persist):
        raise ApiError(
            403, "demo_limit", "Demo permits up to eight transient predictions."
        )
    test_limit = scope.runtime.settings.stripe_test_free_batch_limit
    if not scope.demo and test_limit is not None and count > test_limit:
        entitled = scope.store.connection.execute(
            "select retainiq_private.has_test_subscription(%s) as active", (scope.org,)
        ).fetchone()["active"]
        if not entitled:
            raise ApiError(403, "test_plan_limit", "This batch exceeds the configured test plan limit.")
    if body.persist or count > 32:
        job = queued(
            scope, "predictions", key, body.model_dump(mode="json", exclude_none=True)
        )
        return JSONResponse(
            types.Job.model_validate(job).model_dump(mode="json"), status_code=202
        )
    return {"items": svc.batch(scope, body)}


@private.post(
    "/customers/{customer_id}/predict",
    response_model=types.Prediction,
    tags=["Predictions"],
)
def predict_customer(
    customer_id: UUID, scope: ScopeDep, key: Idempotency = None, explain: bool = False
):
    scope.writable()
    key = key_required(key)
    row = svc.customer_row(scope, customer_id)
    prediction = svc.one(
        scope, {**svc.case(row), "customer_id": row["customer_ref"]}, explain
    )
    return scope.store.save_prediction(row, key, prediction, scope.actor)


@private.get(
    "/customers/{customer_id}/predictions",
    response_model=list[types.Prediction],
    tags=["Predictions"],
)
def history(
    customer_id: UUID,
    scope: ScopeDep,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0, le=10000),
):
    svc.customer_row(scope, customer_id)
    return scope.store.predictions(customer=customer_id, limit=limit, offset=offset)


@read.get(
    "/predictions/summary", response_model=types.SnapshotAnalytics, tags=["Predictions"]
)
def score_summary(scope: ScopeDep, filters: Filters):
    return svc.analytics(scope, filters, "risk-distribution")


@private.get(
    "/predictions/{prediction_id}",
    response_model=types.Prediction,
    tags=["Predictions"],
)
def prediction(prediction_id: UUID, scope: ScopeDep):
    return checked(next(iter(scope.store.predictions(prediction=prediction_id)), None))


@private.get(
    "/predictions/{prediction_id}/explanation",
    response_model=types.Explanation,
    tags=["Explainability"],
)
def saved_explanation(prediction_id: UUID, scope: ScopeDep):
    row = prediction(prediction_id, scope)
    return checked(row.get("explanation"), "explanation_not_stored")


@read.get("/models", response_model=list[types.ModelMetadata], tags=["Models"])
def models(scope: ScopeDep):
    return [model_record(scope)]


def model_record(scope, version=None):
    model = svc.require(scope.runtime, "models")
    r = scope.runtime.model_report
    if version and version != model.bundle["version"]:
        raise ApiError(
            404, "model_not_found", "The requested model version is unavailable."
        )
    return types.ModelMetadata(
        version=model.bundle["version"],
        family=model.bundle["family"],
        data_sha256=r["lineage"]["source_sha256"],
        calibration=model.bundle["calibration"],
        threshold=model.bundle["threshold"],
        feature_set=r["feature_set"],
        limitations=[
            "Cross-sectional benchmark propensity",
            "Unknown currency and forward prediction horizon",
        ],
    )


@read.get("/models/current/monitoring", response_model=dict, tags=["Models"])
def monitoring(scope: ScopeDep):
    from retainiq.services.monitoring import snapshot

    return snapshot(scope)


@read.get("/models/current", response_model=types.ModelMetadata, tags=["Models"])
def current_model(scope: ScopeDep):
    return model_record(scope)


@read.get(
    "/models/current/explainability/global",
    response_model=dict,
    tags=["Explainability"],
)
def global_explanation(scope: ScopeDep):
    m = model_record(scope)
    return {
        "model_version": m.version,
        **scope.runtime.model_report["shap"],
        "interpretation": "Raw model associations, not causal effects.",
    }


@read.get(
    "/models/{model_version}", response_model=types.ModelMetadata, tags=["Models"]
)
def versioned_model(model_version: str, scope: ScopeDep):
    return model_record(scope, model_version)


@read.get("/models/{model_version}/metrics", response_model=dict, tags=["Models"])
def metrics(model_version: str, scope: ScopeDep):
    model_record(scope, model_version)
    r = scope.runtime.model_report
    curves = r["curves"]["test"]

    def sample(x, y):
        count = min(len(x), len(y))
        if count < 2:
            return []
        indices = sorted({i * (count - 1) // min(199, count - 1) for i in range(min(200, count))})
        return [[x[i], y[i]] for i in indices]

    return {
        "held_out_roc": sample(curves["fpr"], curves["tpr"]),
        "held_out_precision_recall": sample(curves["recall"], curves["precision"]),
        "validation_calibration": r["calibration"]["validation_reliability"][r["calibration"]["selected"]],
        "training_configuration": r["configuration"],
        "training_split": r["lineage"]["counts"],
        "validation": r["candidates"][r["selected"]]["validation"],
        "held_out": r["test"],
        "held_out_ci95": r["test_ci95"],
    }


@read.get("/models/{model_version}/card", response_model=dict, tags=["Models"])
def model_card(model_version: str, scope: ScopeDep):
    result = model_record(scope, model_version)
    return {
        **result.model_dump(),
        "intended_use": "Benchmark research and demonstration",
        "unsupported": [
            "Forward churn horizon",
            "Operational decisions without prospective validation",
        ],
    }


@read.get("/models/{model_version}/features", response_model=dict, tags=["Models"])
def model_features(model_version: str, scope: ScopeDep):
    model_record(scope, model_version)
    return scope.runtime.feature_report


@read.get("/segments", response_model=types.SnapshotAnalytics, tags=["Segments"])
@read.get(
    "/segments/summary", response_model=types.SnapshotAnalytics, tags=["Segments"]
)
def segments(scope: ScopeDep, filters: Filters):
    return svc.analytics(scope, filters, "segments")


@read.post("/segments/assign", response_model=types.Projection, tags=["Segments"])
def assign(body: types.Features, scope: ScopeDep):
    from analytics.bi.segmentation import project_customer
    from ml.inference import InputError

    model = svc.require(scope.runtime, "segments")
    try:
        result = scope.runtime.work(
            "segmentation", project_customer, model, body.model_dump()
        )
    except InputError as error:
        result = svc.invalid({"error": error.payload})
    return {
        **result,
        "segmentation_version": scope.runtime.settings.segmentation_version,
    }


@read.get(
    "/segments/{segment_id}", response_model=types.SnapshotAnalytics, tags=["Segments"]
)
@read.get(
    "/segments/{segment_id}/profile",
    response_model=types.SnapshotAnalytics,
    tags=["Segments"],
)
def segment(segment_id: SegmentID, scope: ScopeDep, filters: Filters):
    data = segments(
        scope,
        types.Filters.model_validate(
            {**filters.model_dump(), "segment_id": segment_id}
        ),
    )
    if not data["groups"]:
        raise ApiError(
            404, "segment_not_found", "The segment is unavailable in this scope."
        )
    return data


@read.get(
    "/segments/{segment_id}/customers",
    response_model=types.CustomerPage,
    tags=["Segments"],
)
def segment_customers(segment_id: SegmentID, scope: ScopeDep, filters: Filters):
    return customers(
        scope,
        types.Filters.model_validate(
            {**filters.model_dump(), "segment_id": segment_id}
        ),
    )


@read.get("/intelligence-map", response_model=types.MapResult, tags=["Map"])
def intelligence_map(scope: ScopeDep, query: Annotated[types.MapQuery, Query()]):
    filters = types.Filters.model_validate(query.model_dump(exclude={"points"}))
    return svc.map_result(scope, filters, query.points)


@read.get("/intelligence-map/metadata", response_model=types.MapResult, tags=["Map"])
def map_metadata(scope: ScopeDep, filters: Filters):
    return svc.map_result(scope, filters, 0)


@read.get("/intelligence-map/segments", response_model=types.MapResult, tags=["Map"])
def map_segments(scope: ScopeDep, filters: Filters):
    return svc.map_result(scope, filters, 0)


@read.get(
    "/intelligence-map/customers/{customer_id}",
    response_model=types.MapResult,
    tags=["Map"],
)
def map_customer(customer_id: Ref, scope: ScopeDep):
    return svc.map_result(scope, types.Filters(), 1, customer_id)


@read.get("/analytics/workspace-overview", response_model=dict[str, types.SnapshotAnalytics], tags=["Analytics"])
def workspace_overview(scope: ScopeDep, filters: Filters):
    """Build dashboard panels from one RLS-scoped snapshot."""
    snapshot = svc.frame_for(scope, filters, segments=scope.runtime.segments is not None)
    result = {
        kind: svc.analytics(scope, filters, kind, snapshot=snapshot)
        for kind in ("overview", "contracts", "segments", "exposure-by-segment", "risk-value-matrix")
    }
    priority = types.PriorityQuery.model_validate(filters.model_dump() | {"limit": 5, "offset": 0})
    result["priority"] = priority_rows(scope, priority, snapshot=snapshot)
    return result


def add_analytic(path, kind, tag):
    def endpoint(scope: ScopeDep, filters: Filters):
        return svc.analytics(scope, filters, kind)

    endpoint.__doc__ = (
        f"Compute {kind.replace('-', ' ')} using one RLS-scoped snapshot."
    )
    read.add_api_route(
        path,
        endpoint,
        name=path.strip("/").replace("/", "_"),
        methods=["GET"],
        response_model=types.SnapshotAnalytics,
        tags=[tag],
    )


for name in (
    "overview",
    "churn",
    "risk-distribution",
    "customer-value",
    "contracts",
    "service-adoption",
    "segments",
    "financial-exposure",
    "risk-value-matrix",
    "insights",
):
    add_analytic(f"/analytics/{name}", name, "Analytics")
for name in (
    "overview",
    "exposure",
    "exposure-by-segment",
    "exposure-by-risk",
    "top-exposure-customers",
    "concentration",
):
    add_analytic(f"/revenue/{name}", name, "Revenue")


@read.post(
    "/simulations/what-if", response_model=types.WhatIfResult, tags=["Simulations"]
)
def what_if(body: types.WhatIf, scope: ScopeDep):
    return svc.scenario(scope, body)


@read.get(
    "/retention/priorities", response_model=types.SnapshotAnalytics, tags=["Retention"]
)
def priorities(scope: ScopeDep, query: Annotated[types.PriorityQuery, Query()]):
    return priority_rows(scope, query)


def priority_rows(scope, query, *, snapshot=None):
    from analytics.bi.business import rank

    filters = types.Filters.model_validate(
        query.model_dump(exclude={"mode", "capacity"})
    )
    frame, cohort = snapshot if snapshot is not None else svc.frame_for(scope, filters)
    result = rank(
        frame, query.mode, query.capacity if query.mode == "capacity" else None
    )
    fields = [
        "customer_ref",
        "priority_rank",
        "priority_score",
        "ranking_reason",
        "value_tier",
        "risk_category",
        "propensity",
        "exposure_proxy",
    ]
    return svc.envelope(
        scope,
        cohort,
        {"ranked": len(result), "mode": query.mode},
        result.iloc[filters.offset : filters.offset + filters.limit][fields].to_dict(
            "records"
        ),
    )


@read.get(
    "/retention/recommendations",
    response_model=list[types.Customer360Response],
    tags=["Retention"],
)
def recent_recommendations(
    scope: ScopeDep, query: Annotated[types.RecommendationQuery, Query()]
):
    rows = priority_rows(scope, types.PriorityQuery.model_validate(query.model_dump()))[
        "groups"
    ]
    return [svc.customer360(scope, row["customer_ref"], False) for row in rows]


@read.get(
    "/retention/summary", response_model=types.SnapshotAnalytics, tags=["Retention"]
)
def retention_summary(scope: ScopeDep, filters: Filters):
    return svc.analytics(scope, filters, "risk-value-matrix")


@read.post(
    "/retention/optimize", response_model=types.SnapshotAnalytics, tags=["Retention"]
)
@read.post(
    "/retention/scenario", response_model=types.SnapshotAnalytics, tags=["Retention"]
)
@read.post(
    "/revenue/scenario", response_model=types.SnapshotAnalytics, tags=["Revenue"]
)
def optimize(body: types.Budget, scope: ScopeDep):
    return svc.optimize(scope, body)


@private.get("/jobs", response_model=list[types.Job], tags=["Jobs"])
def jobs(
    scope: ScopeDep,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0, le=10000),
):
    return scope.store.jobs(limit=limit, offset=offset)


@private.get("/jobs/{job_id}", response_model=types.Job, tags=["Jobs"])
def job(job_id: UUID, scope: ScopeDep):
    return checked(next(iter(scope.store.jobs(job_id)), None))


@private.post("/jobs/{job_id}/cancel", response_model=types.Job, tags=["Jobs"])
def cancel(job_id: UUID, scope: ScopeDep):
    scope.writable()
    return scope.store.cancel(job_id, scope.actor)


@private.get("/reports", response_model=list[types.ReportRecord], tags=["Reports"])
def reports(
    scope: ScopeDep,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0, le=10000),
):
    scope.writable()
    return scope.store.reports(limit=limit, offset=offset)


@private.post(
    "/reports/generate", status_code=202, response_model=types.Job, tags=["Reports"]
)
def report_generate(body: types.FileReport, scope: ScopeDep, key: Idempotency = None):
    return queued(scope, "report", key, body.model_dump(mode="json"))


@private.get(
    "/reports/{report_id}", response_model=types.ReportRecord, tags=["Reports"]
)
def report(report_id: UUID, scope: ScopeDep):
    scope.writable()
    return checked(next(iter(scope.store.reports(report_id)), None))


@private.get(
    "/reports/{report_id}/download",
    tags=["Reports"],
    response_class=Response,
    responses={200: {"content": {"text/csv": {}, "application/json": {}, "application/pdf": {}}}},
)
def download(report_id: UUID, scope: ScopeDep):
    scope.writable()
    row = scope.store.download(report_id, scope.actor)
    media = {"csv": "text/csv", "json": "application/json", "pdf": "application/pdf"}[row["format"]]
    return Response(
        row["content"],
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="retainiq-{row["kind"]}-{report_id}.{row["format"]}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


def add_export(kind):
    def endpoint(body: types.FileReport, scope: ScopeDep, key: Idempotency = None):
        return queued(
            scope,
            "report",
            key,
            body.model_copy(update={"kind": kind}).model_dump(mode="json"),
        )

    private.add_api_route(
        f"/exports/{kind}",
        endpoint,
        methods=["POST"],
        status_code=202,
        name=f"export_{kind}",
        response_model=types.Job,
        tags=["Reports"],
    )


for name in ("customers", "predictions", "analytics"):
    add_export(name)

router = APIRouter()
router.include_router(read)
router.include_router(private)
router.include_router(read, prefix="/demo", dependencies=[Depends(mark_demo)])
