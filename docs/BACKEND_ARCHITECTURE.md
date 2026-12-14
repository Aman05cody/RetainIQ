# Phase 6 backend architecture

RetainIQ serves `/api/v1` through the existing FastAPI application. PostgreSQL owns business state, organization membership, jobs and report bytes. Each API process loads trusted model versions once.

```mermaid
flowchart LR
    N[Next.js server or demo caller] --> A[Uvicorn and FastAPI]
    A --> M[Limits, request IDs, JWT and workspace scope]
    M --> S[Domain services]
    S --> F[Frozen ML, SHAP and Phase 5 analytics]
    S --> R[Parameterized repository]
    R --> P[(PostgreSQL with RLS)]
    J[Lease worker] --> P
    J --> S
```

| Layer | Code | Responsibility |
| --- | --- | --- |
| Lifecycle | `backend/retainiq/main.py`, `core/` | Settings, pools, model state, counters, startup and shutdown |
| HTTP | `api/v1/routes.py`, `schemas/platform.py` | Methods, validation, response contracts |
| Boundaries | `dependencies/auth.py`, `middleware/`, `api/errors.py` | Scoped roles, safe errors, limits and telemetry |
| Data | `repositories/store.py`, `supabase/migrations/` | Filters, SQL parameters, tenant ownership and audit |
| Domain | `services/` | Adapt existing Phase 2, 4 and 5 pipelines |
| Jobs | `jobs/worker.py` | Claim, retry and commit work |

ASGI receives requests and streams bytes. Synchronous route and scope functions run blocking PostgreSQL and CPU work in a thread pool. The function-scoped dependency commits before sending a success response. Startup keeps health available while readiness reports unavailable dependencies. Workers have separate pools. Size deployments with the number of Uvicorn processes, model copies, connection pools and worker consumers in mind.
