# Deployment and recovery

```mermaid
flowchart LR
  U[User browser] --> F[Next.js server]
  F -->|Scoped API requests| A[FastAPI CPU service]
  F -->|Account flows| S[Supabase Auth]
  A -->|Verify signing keys| S
  A -->|Role and tenant scoped SQL| P[Supabase PostgreSQL]
  A --> W[Persistent report and import worker]
  W --> P
  A --> R[Verified model and segmentation artifacts]
  F --> G[Groq evidence ordering]
  A -->|Test sessions only| T[Stripe test mode]
  T -->|Signed events| A
```

## Native Windows development

From the repository root with PostgreSQL running, provision the Phase 6 API and worker logins using the [backend setup](learning/PHASE_06_BACKEND_ENGINEERING.md). Apply every migration in order as the migration owner. Populate database and artifact environment variables from local templates. Start the API.

```powershell
$env:PYTHONPATH = "$(Get-Location);$((Resolve-Path backend).Path)"
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
uv sync --project backend --locked --group data --group analysis --group modeling
uv run --project backend --locked --group data --group analysis --group modeling python -m uvicorn retainiq.main:create_app --factory --host 127.0.0.1 --port 8002
```

In a second terminal, from the same root:

```powershell
Set-Location frontend
npm.cmd ci
$env:BACKEND_API_URL = 'http://127.0.0.1:8002'
$env:BACKEND_REQUEST_TIMEOUT_MS = '24000'
npm.cmd run build
npm.cmd run start -- --hostname 127.0.0.1
```

Verify connectivity with `uv run --project backend --locked python tests/check_running_services.py --require-ready` from the root. PostgreSQL roles, candidate setup, routing and artifact pins are listed in `backend/.env.example` and `frontend/.env.example`. Backend requires `API_DATABASE_URL`, `WORKER_DATABASE_URL`, `MODEL_VERSION`, `SEGMENTATION_VERSION`, `ARTIFACT_ROOT` and the demo organization, actor and run IDs for the complete benchmark. CORS and trusted host settings must list exact approved domains. Supabase, Stripe test mode and Groq have separate keys and scopes.

## Containers

- Start a local database, if needed, with `docker compose -f infrastructure/data.compose.yaml up -d`. Load its credentials through the environment and apply migrations and the verified benchmark before starting analytics.
- Build using `docker build -f backend/Dockerfile .` from the repository root and `docker build frontend` for Next.js. The backend context deliberately contains the shared ML and analytics modules. Production containers run as unprivileged users. The frontend image includes static public assets and server output.
- Use `docker compose -f infrastructure/compose.yaml up --build` with private env files for both services. Bind the verified model and segmentation directory read-only through `RETAINIQ_ARTIFACT_DIR`. Ensure immutable artifact files are readable to container UID 10001 without granting it ownership of the deployment source. Place the database on a reachable, approved connection. Inside containers, host loopback names point to that container.
- Docker health probes use FastAPI readiness. Data remains in PostgreSQL and is never stored in image layers. The settings keep development ports bound to local host only.

## Hosted boundaries

1. Prepare the approved Supabase project, apply migrations using a separate operator and provision least-privilege PostgreSQL logins. For application workloads choose the appropriate pool mode and confirm transaction-local role settings work through it. Protect the project URL, API and worker DSNs, test billing DSN and provider credentials independently.
2. Deploy the backend Dockerfile from the repository root to a CPU host that can run the job worker continuously and mount the verified artifacts. Use no dedicated GPU. Set process concurrency and a persistent DB connection budget. Verify cold start, memory and container limits against the host's current plan before selecting it.
3. Configure Vercel with root directory `frontend`, Node 24, the locked npm install, and the Next.js production build. Set server-only `BACKEND_API_URL`, `BACKEND_REQUEST_TIMEOUT_MS`, the exact HTTPS `SITE_ORIGIN`, and required provider variables. Route browser sessions to Next.js and keep the backend's trusted hosts explicit.
4. Configure Supabase redirect allowlists and Stripe **test** callback URLs exactly as described in [SaaS operations](learning/PHASE_09_SAAS_OPERATIONS.md). Use a trusted secret store and no live billing key. Configure `NODE_USE_ENV_PROXY=1` only on hosts that require the managed HTTPS proxy.
5. Test the staging configuration. Compare readiness, imports, saved reports, scoped memberships, model pins, amount units, checkout state and browser behavior. Record observed cold start and request times. A passing local build does not establish the real host's available memory or runtime limits.

## Sizing and published plan limits

Local observation on 2026-12-14 measured 420,416 KiB API RSS and 167,216 KiB Next RSS. The frozen model and segmentation estimator bundles are 9,342 and 6,329 bytes, with 1,256,261 and 16,717 bytes of associated version files. Plan space for the locked scientific dependencies and container layers beyond the artifacts. The API memory includes its process and libraries. It excludes measured peak load, deployment overhead and PostgreSQL. A starting staging test with 1 GiB for one API process leaves more room for peak work than a 512 MB service. Confirm actual memory before choosing a plan. See [local measurements](assets/phase-09/local-performance.json).

| Service | Published limits reviewed | Implication for RetainIQ |
| --- | --- | --- |
| Vercel Functions with Fluid compute | Hobby lists 2 GB memory and 300 seconds maximum. Pro lists up to 4 GB and 800 seconds generally available. Hobby use is subject to its personal/non-commercial terms. [Functions limits](https://vercel.com/docs/functions/limitations) · [Terms](https://vercel.com/legal/terms) | Use the frontend as the site and server-rendered API intermediary. Retain the app request deadline and async job model. Check plan eligibility and the actual project configuration before publication. |
| Render free web service | The pricing page lists 512 MB RAM. The free service spins down after 15 idle minutes, and free web services cannot attach persistent disks. [Pricing](https://render.com/pricing) · [Free service limits](https://render.com/docs/free) | This is a candidate for a constrained public demo with externally stored database and trusted immutable artifacts. Cold starts, worker suspensions, memory headroom and secret configuration need an actual trial. An always-available private worker requires compatible hosting. |
| Supabase Free | Published limits include a 500 MB database and 50,000 monthly active users. Inactive free projects are subject to pausing. [Pricing](https://supabase.com/pricing) | Suitable to evaluate for a small benchmark demo. Private retention data, report bytes, backup plans and acceptable availability need capacity and operating review. |

Plan availability and terms can change. The public release runs Next.js on Vercel Hobby and FastAPI on Render Free, with PostgreSQL and private artifact storage on Supabase. A measured idle wake-up took 66.4 seconds and the highest memory sample during release verification was about 229 MiB of 512 MiB. The public frontend request deadline is 30 seconds. Private account flows and the asynchronous worker are outside the verified hosted release. See the production links and environment variable table in the [README](../README.md).

## Recovery and operation

Before migrations, take a scoped PostgreSQL backup with the approved backup identity. Keep its encryption and access independent of the application/API role. Use the disposable drill before restoring private data. Backup encryption, remote retention, residency, RTO and RPO require the owner to approve real operating targets. This phase does not provision a hosted environment.

```powershell
uv run --project backend --locked python scripts/drill_local_restore.py --pg-bin 'C:\Program Files\PostgreSQL\16\bin'
```

The drill creates two randomly named empty local databases, applies the schema, backs up a clearly synthetic fixture, restores it, and verifies owner visibility and cross-tenant denial. It removes only the fixture databases. Set `RETAINIQ_TEST_ADMIN_DSN` to the disposable local server administrator first. This exercise does not restore provider-managed Auth assets or backups containing real customer data. For model rollback, follow the [model operations procedure](learning/PHASE_09_MLOPS.md).
