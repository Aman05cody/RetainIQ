# RetainIQ API v1

Open Swagger UI at `http://127.0.0.1:8002/docs`, ReDoc at `/redoc`, and JSON OpenAPI at `/openapi.json`. The versioned checked-in contract is [openapi-v1.json](openapi-v1.json). Run the public [Python collection](../scripts/phase06_api.py) or the [HTTP collection](retainiq-api.http) with VS Code REST Client. The private requests read `RETAINIQ_ACCESS_TOKEN` and `RETAINIQ_ORGANIZATION_ID` from the environment.

Private calls send `Authorization: Bearer <user-access-token>` and `X-Organization-ID: <workspace-uuid>`. The public demo uses `/api/v1/demo`. Demo operation paths and verbs are marked in the inventory. Start a retryable import, report, persisted score or queued batch with `Idempotency-Key`. Keep the same payload and key when retrying after a timeout.

Customer queries take bounded `limit` and `offset`, with fixed sort names and an ID tie-break. Use `next_offset` to continue. Snapshot filters include segment, risk, contract, value tier, internet type, charge and tenure. Empty analytical cohorts return counts of zero and nullable ratios. Missing resources return 404. Map points have independent caps and deterministic sampling. Demo only accepts the pinned import.

| Status | Meaning |
| --- | --- |
| 200, 201, 202, 204 | Read or compute, created resource, accepted job, or archived record with no response body |
| 400 | Supply the workspace, correct the HTTP input, or add a required idempotency key |
| 401, 403, 404 | Authentication required, permission denied, or absent resource in scope |
| 409 | Existing source key, conflicting replay, or an incompatible work state |
| 413, 422 | Narrow the requested payload or cohort, or correct validated fields |
| 429 | Retry after the indicated delay |
| 500, 503 | Internal failure, or a dependency/model/worker is unavailable |

Validation errors return `error.code`, `error.message`, `error.request_id` and optional `error.fields` carrying safe locations and codes. The request ID is also in the response header. Readiness has its own typed status shape.

Use raw `text/csv` bytes for upload. The body must match the ordered [dataset schema](../backend/retainiq/data/telco.schema.json). Poll the job by its ID, then retrieve the dataset ID from its result. Batch requests accept `records` or `customer_refs`, one to 256 items. Transient requests above 32 are queued, explanations support up to 32, and demo scoring supports up to eight transient cases. Persisted batch items must use workspace customer references. Item-level validation failures stay in the corresponding batch position. Stored scores reflect their feature snapshot and model version.

Reports return JSON or UTF-8 CSV with a BOM. Customer and analytics CSVs expose scalar fields as columns for spreadsheet and Power BI ingestion. A report download expires after 24 hours and is checked against the current role and owner. Do not reuse a private report ID as a public link.

Analytics responses provide source units, import and model information, and the `history` state. No historical trend or forward churn horizon is available in the source. What-if modifications are transient. Scenario retention budgets and effects are user assumptions, so outputs describe hypothetical decisions.

## Complete endpoint inventory

Paths are relative to `/api/v1`. **Demo** means the same operation is also exposed with `/demo` before the listed path. Health and version routes are independently public.


### Analytics

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| GET | /analytics/overview | 200 | Yes |
| GET | /analytics/churn | 200 | Yes |
| GET | /analytics/risk-distribution | 200 | Yes |
| GET | /analytics/customer-value | 200 | Yes |
| GET | /analytics/contracts | 200 | Yes |
| GET | /analytics/service-adoption | 200 | Yes |
| GET | /analytics/segments | 200 | Yes |
| GET | /analytics/financial-exposure | 200 | Yes |
| GET | /analytics/risk-value-matrix | 200 | Yes |
| GET | /analytics/insights | 200 | Yes |


### Customers

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| GET | /customers | 200 | Yes |
| POST | /customers | 201 | — |
| GET | /customers/{customer_id} | 200 | Yes |
| PATCH | /customers/{customer_id} | 200 | — |
| DELETE | /customers/{customer_id} | 204 | — |
| GET | /customers/{customer_id}/360 | 200 | Yes |


### Datasets

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| GET | /datasets | 200 | — |
| POST | /datasets/validate | 200 | — |
| POST | /datasets/import | 202 | — |
| GET | /datasets/{dataset_id} | 200 | — |
| GET | /datasets/{dataset_id}/schema | 200 | — |
| GET | /datasets/{dataset_id}/import-report | 200 | — |
| GET | /datasets/{dataset_id}/quality | 200 | — |


### Explainability

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| GET | /customers/{customer_id}/explanation | 200 | Yes |
| POST | /predictions/explain | 200 | Yes |
| GET | /models/current/explainability/global | 200 | Yes |
| GET | /predictions/{prediction_id}/explanation | 200 | — |


### Jobs

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| GET | /jobs | 200 | — |
| GET | /jobs/{job_id} | 200 | — |
| POST | /jobs/{job_id}/cancel | 200 | — |


### Map

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| GET | /intelligence-map | 200 | Yes |
| GET | /intelligence-map/metadata | 200 | Yes |
| GET | /intelligence-map/segments | 200 | Yes |
| GET | /intelligence-map/customers/{customer_id} | 200 | Yes |


### Models

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| GET | /models | 200 | Yes |
| GET | /models/current | 200 | Yes |
| GET | /models/{model_version} | 200 | Yes |
| GET | /models/{model_version}/metrics | 200 | Yes |
| GET | /models/{model_version}/card | 200 | Yes |
| GET | /models/{model_version}/features | 200 | Yes |


### Predictions

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| POST | /predictions/single | 200 | Yes |
| POST | /predictions/batch | 200, 202 | Yes |
| GET | /predictions/summary | 200 | Yes |
| POST | /customers/{customer_id}/predict | 200 | — |
| GET | /customers/{customer_id}/predictions | 200 | — |
| GET | /predictions/{prediction_id} | 200 | — |


### Reports

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| GET | /reports | 200 | — |
| POST | /reports/generate | 202 | — |
| GET | /reports/{report_id} | 200 | — |
| GET | /reports/{report_id}/download | 200 | — |
| POST | /exports/customers | 202 | — |
| POST | /exports/predictions | 202 | — |
| POST | /exports/analytics | 202 | — |


### Retention

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| GET | /customers/{customer_id}/recommendations | 200 | Yes |
| GET | /retention/priorities | 200 | Yes |
| GET | /retention/recommendations | 200 | Yes |
| GET | /retention/summary | 200 | Yes |
| POST | /retention/scenario | 200 | Yes |
| POST | /retention/optimize | 200 | Yes |


### Revenue

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| GET | /revenue/overview | 200 | Yes |
| GET | /revenue/exposure | 200 | Yes |
| GET | /revenue/exposure-by-segment | 200 | Yes |
| GET | /revenue/exposure-by-risk | 200 | Yes |
| GET | /revenue/top-exposure-customers | 200 | Yes |
| GET | /revenue/concentration | 200 | Yes |
| POST | /revenue/scenario | 200 | Yes |


### Segments

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| GET | /segments/summary | 200 | Yes |
| GET | /segments | 200 | Yes |
| POST | /segments/assign | 200 | Yes |
| GET | /segments/{segment_id}/profile | 200 | Yes |
| GET | /segments/{segment_id} | 200 | Yes |
| GET | /segments/{segment_id}/customers | 200 | Yes |


### Simulations

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| POST | /simulations/what-if | 200 | Yes |


### System

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| GET | /health | 200 | — |
| GET | /version | 200 | — |
| GET | /health/live | 200 | — |
| GET | /health/ready | 200 | — |


### Workspace

| Method | Path | Success | Demo |
| --- | --- | --- | --- |
| GET | /me | 200 | — |
| GET | /admin/metrics | 200 | — |

## Verified responses

See [live smoke examples](phase06-api-examples.json) for complete prediction, Customer 360, analytics and what-if JSON. The single-prediction input is illustrative. All returned scores and aggregates came from the API using the pinned artifacts and public benchmark data.

## Dashboard model evaluation

The existing model metrics response includes bounded samples of the frozen held-out ROC and precision–recall curves, validation-only calibration bins, and the registered training configuration and split counts. Curve samples preserve both endpoints and use at most 200 observations per curve.

`GET /api/v1/analytics/workspace-overview` and its demo equivalent return the dashboard rollups in a single response keyed by panel. The endpoint accepts the existing cohort filters and computes each output from the same RLS-scoped data frame and import.

## Phase 8 Copilot boundary

Next.js handles `POST /api/workspace-copilot/{scope}` for the `dashboard` and `workspace` scopes. The route uses same-origin JSON requests with a 600-character question and optional customer reference or segment. Responses contain the selected tool, metric definitions, bounded evidence, applied filters, dataset and model version when available, and an internal source link. A supported query without configured Groq credentials returns HTTP 503. Unsupported tools and unavailable arguments return HTTP 422. The private scope verifies current membership through FastAPI. The provider receives only product-defined topic and section labels. See the [Phase 8 guide](learning/PHASE_08_ENTERPRISE_APPLICATION.md) for the full trust boundary, limits and evaluation commands.
