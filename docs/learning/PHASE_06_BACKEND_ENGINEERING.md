# Phase 6 backend engineering

## Local startup in Windows PowerShell

Run the [Phase 2 database and dataset setup](../ETL_PIPELINE.md) first. Recover or reproduce the trusted [Phase 4 model](../MODEL_TRAINING.md) and [Phase 5 run](PHASE_05_BUSINESS_INTELLIGENCE.md). Use the versions and run UUID from those procedures. A fresh Phase 2 setup now applies all migrations, including the two below. On an existing Phase 5 database, run each new migration once with PostgreSQL 16 `psql` available.

```powershell
$env:PYTHONPATH = (Resolve-Path backend).Path
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
uv python install 3.11.18
uv sync --project backend --locked --group data --group analysis --group modeling
psql -h 127.0.0.1 -p 55432 -U retainiq_admin -W -d retainiq -v ON_ERROR_STOP=1 -f supabase/migrations/20261213000300_api_platform.sql
psql -h 127.0.0.1 -p 55432 -U retainiq_admin -W -d retainiq -v ON_ERROR_STOP=1 -f supabase/migrations/20261213000400_api_read_performance.sql
```

Run the following once to provision the local fast-path demo viewer and two dedicated application roles. Point the DSNs at the local database, and replace the indicated run UUID with the one printed by the Phase 5 local BI workflow. Copy `backend/.env.example` only on first setup or set equivalent process variables as below. For hosted Supabase, provision server-side roles and memberships against the actual project, apply migrations with your authorized operator, and use its HTTPS Auth origin.

```powershell
$env:RETAINIQ_API_PASSWORD = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$env:RETAINIQ_WORKER_PASSWORD = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
psql -h 127.0.0.1 -p 55432 -U retainiq_admin -W -d retainiq -v ON_ERROR_STOP=1 -f supabase/local/api_roles.sql
$env:API_DATABASE_URL = "postgresql://retainiq_local_api:$env:RETAINIQ_API_PASSWORD@127.0.0.1:55432/retainiq"
$env:WORKER_DATABASE_URL = "postgresql://retainiq_local_worker:$env:RETAINIQ_WORKER_PASSWORD@127.0.0.1:55432/retainiq"
$env:MODEL_VERSION = '4fd18808f1e672d0'
$env:SEGMENTATION_VERSION = 'e598080f5b3b8fa7'
$env:DEMO_ORG_ID = 'b2000000-0000-4000-8000-000000000001'
$env:DEMO_ACTOR_ID = 'b1000000-0000-4000-8000-000000000006'
$env:DEMO_RUN_ID = Read-Host 'Enter the run UUID printed by Phase 5'
uv run --project backend --locked --group data --group analysis --group modeling uvicorn retainiq.main:create_app --factory --host 127.0.0.1 --port 8002 --no-access-log
```

Retain your local role secrets in an approved local secrets store for later restarts. Open `http://127.0.0.1:8002/docs`, `/redoc`, and `/api/v1/health/ready`. Private API authentication also requires `SUPABASE_URL` and a workspace membership for the signed-in user. In a second PowerShell window start Next.js.

```powershell
Set-Location frontend
if (-not (Test-Path .env.local)) { Copy-Item .env.example .env.local }
npm.cmd ci
npm.cmd run dev
```

## Automated and manual tests

Use the localhost disposable-test administrator DSN from [Phase 2](../ETL_PIPELINE.md). Private integration tests create and drop isolated databases. Use the Phase 2 demo operator's `DATABASE_URL` for the read-only reconciliation check and your actual local import ID. The ML regression requires trusted artifacts.

```powershell
$env:PYTHONPATH = (Resolve-Path backend).Path
$env:RETAINIQ_ML_VERSION = '4fd18808f1e672d0'
$env:RETAINIQ_ANALYSIS_IMPORT_ID = Read-Host 'Enter the local Phase 2 import UUID'
uv run --project backend --locked --group data --group analysis --group modeling python -m pytest backend/tests ml/tests analytics/bi/tests tests -q
uv run --project backend --locked python scripts/phase06_api.py
uv run --project backend --locked python tests/check_running_services.py
Set-Location frontend
npm.cmd run format:check
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
```

## Request and execution walkthrough

```mermaid
sequenceDiagram
    participant B as Client
    participant U as Uvicorn / ASGI
    participant F as FastAPI
    participant S as Scoped dependency
    participant D as PostgreSQL
    B->>U: HTTPS via ingress
    U->>F: ASGI request events
    F->>F: Request ID, byte limit and schema validation
    F->>S: Verified access token and workspace selection
    S->>D: Begin and establish local role and subject
    F->>D: Parameterized, RLS-scoped query
    D-->>F: Result and commit
    F-->>B: Status, headers and JSON DTO
```

| Concept and repository entry | Walkthrough | Exercise and a common mistake |
| --- | --- | --- |
| HTTP, HTTPS and REST in `api/v1/routes.py` | `GET /customers` reads a resource collection and `POST /customers` creates a resource. HTTPS encrypts the connection. Body, path, query and headers carry separate concerns. Status 202 accepts future work, 204 has no body and 422 reports validation. | Run the request collection and locate method, status and request ID. Treating accepted jobs as completed loses failure states. |
| ASGI, Uvicorn and event loops in `main.py` | Uvicorn translates socket traffic to ASGI events. The lifespan context opens runtime resources before `yield` and closes them after it. Async middleware yields on I/O. FastAPI moves `def` routes to a thread pool. | Compare a health request during a map computation. A blocking call within `async def` can suspend the event loop's other work. |
| Pydantic, DTOs and JSON in `schemas/platform.py` | `Input` forbids unknown fields. `Features` checks field types. `WhatIf.source` enforces exactly one input source and actionable changes. `Prediction` defines the allowed output shape. JSON sends structured UTF-8 data. | Send a scalar in place of `features`, then read the safe validation location. Generic dicts let invalid inputs propagate. |
| Routers, dependencies and middleware in `main.py` and `dependencies/auth.py` | Routers group endpoints under a version. A dependency receives context, authenticates it and yields a scope. Middleware surrounds the request and records timing and IDs across outcomes. | Trace one route through `get_scope`. Keep the transaction dependency function-scoped so a commit failure can become an API error. |
| Services, repositories, SQLAlchemy and ORM concepts in `services/platform.py` and `repositories/store.py` | Routes delegate ML and analytics to services. The repository binds values and joins referenced rows. An ORM maps objects to tables, while SQLAlchemy offers Core and ORM. RetainIQ builds on the established psycopg SQL layer. | Trace `customer_row` to its COALESCE and tenant join. Concatenating user input into SQL is unsafe. |
| Pooling and transactions in `core/runtime.py` and `store.py` | `make_pool` caps connection counts. `connection()` owns rollback or commit. `set_subject` sets role and claims only for the transaction. Local UTC keeps timestamps consistent. | Verify a connection may be reused for two users without carrying prior claims. Setting role at session level can leak scope. |
| JWT and multi-tenancy in `dependencies/auth.py` and migrations | Verify signature and registered claims first. Use the subject and membership for RBAC. RLS enforces row visibility separately. Composite references enforce same-tenant joins. | Explain why an organization header grants no permissions. Test an ID from another organization with a valid signed token. |
| CORS, rate limits and safe requests in `middleware/limits.py` | CORS limits which browser origins may read a cross-origin response. The middleware checks Content-Length and streamed bytes. An IP bucket refills over time. | Send two bad-sized requests and inspect 413. CORS neither validates JWTs nor blocks direct HTTP clients. |
| Caching in `core/runtime.py` | Reuse immutable verified model and metadata state for the process. Keep tenant analytics uncached. Shared result caching would require tenant, dataset, model, segmentation, filters and permission in the key. | Describe cache invalidation after a dataset import. A dashboard-only cache key risks crossing workspaces. |
| Background jobs in `jobs/worker.py` | Claim once per attempt, open a business transaction as the original actor, lock the attempt and commit side effects with completion. | Label a synthetic fixture lease expired and observe a new attempt. In-process fire-and-forget has no persistent recovery. |
| Artifact serving in `ml/registry.py` and `core/runtime.py` | Load only the exact trusted version after checking its manifest. Serve the trained preprocessing, calibration, raw explanation and fitted coordinate transform. | Remove a test model version and check 503 readiness. Never deserialize arbitrary uploads. |
| OpenAPI, Swagger and tests in `scripts/export_openapi.py` and `backend/tests/test_platform.py` | Export schema and generate TypeScript types. Exercise actual route contracts with TestClient and local PostgreSQL while replacing only the external JWKS network call. | Compare a private operation's security with its demo equivalent. Unit mocks alone cannot verify database row policies. |
| Logs, monitoring and benchmarks in `middleware/requests.py` and `scripts/phase06_api.py` | Logs correlate a request ID with safe event metadata. Use counts, duration distributions and readiness to understand behavior. Warm a route before measuring p50 and p95. | Rerun the map while varying point counts. Separate cold load, compute and serialization. Do not include secrets in logs. |
| Frontend and environment in `frontend/src/lib/api/platform.ts` and `core/config.py` | Set the API origin outside the build. Next.js composes timeout and caller cancellation, forwards credentials, and returns generated contracts. Configure production CORS, ingress and trusted hosts deliberately. | Turn off the API and see the health error. `NEXT_PUBLIC` values are visible to browsers. |

## Interview checks

| Question | Answer |
| --- | --- |
| Why use HTTP 202 and a separate job resource? | Durable work can outlive the request. Polling gives the client a stable owner-scoped status and outcome. |
| How are authentication and authorization different? | Token validation establishes the identity. Membership and role determine what the identity can access. |
| Does a rollback cover both scoring and its job? | It covers database score writes and job completion in the same worker transaction. |
| Why verify a checksum before deserialization? | It detects unexpected bytes. The manifest still requires a trusted distribution channel. |
| When is async useful? | It lets other coroutines run while waiting on async I/O. Native CPU work requires a bounded sync thread or a separate compute process. |
| How do you debug one bad response? | Capture request ID, check the status and safe error code, then search the structured logs and reproduce with a scoped local fixture. |
| How do pooling and RLS interact? | Use one transaction-local role and subject per request, and explicit tenant filters as a second boundary. |
| Why can a small p95 equal the maximum? | At eight observations the nearest-rank 95th percentile selects observation eight. Report the sample count. |

See [API reference](../API_REFERENCE.md), [security](../BACKEND_SECURITY.md), [database integration](../DATABASE_INTEGRATION.md), [ML deployment](../ML_DEPLOYMENT.md), [jobs](../BACKGROUND_JOBS.md) and [frontend integration](../FRONTEND_API_INTEGRATION.md).
