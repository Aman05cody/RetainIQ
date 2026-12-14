# Local setup

For the complete API with database roles, trusted model artifacts and the public benchmark, follow the [Phase 6 Windows startup](learning/PHASE_06_BACKEND_ENGINEERING.md).

The [Phase 2 ETL setup](ETL_PIPELINE.md) covers optional data dependencies, PostgreSQL, and local integration tests.

## Windows and VS Code

Install Git, Node.js 24 LTS with npm, and uv. For example, install uv with `winget install --id astral-sh.uv --exact`, then open a new PowerShell terminal. uv can install the project's pinned Python 3.11.18 runtime, so a separate Python installer is optional. Open the RetainIQ directory in VS Code and create two PowerShell terminals rooted there. Select `backend\.venv\Scripts\python.exe` as the VS Code Python interpreter after setup.

Run the backend in the first terminal.

```powershell
Set-Location backend
Copy-Item .env.example .env
uv python install 3.11.18
uv venv --python 3.11.18
uv sync --locked
. .\.venv\Scripts\Activate.ps1
python -m uvicorn retainiq.main:create_app --factory --reload --port 8002 --no-access-log
```

Virtual environment activation is optional. If PowerShell policy prevents activation, the equivalent server command is `uv run --locked uvicorn retainiq.main:create_app --factory --reload --port 8002 --no-access-log`.

Run the frontend in the second terminal.

```powershell
Set-Location frontend
Copy-Item .env.example .env.local
npm.cmd ci
npm.cmd run dev
```

Copy each example file on first setup. For subsequent runs, keep your existing local environment file. The `npm.cmd` wrapper works in PowerShell setups that restrict execution of `npm.ps1`.

Open http://localhost:3000/diagnostics for the engineering health check. The homepage and the public benchmark preview are covered in the [Phase 7 guide](learning/PHASE_07_CREATIVE_FRONTEND.md). When the API is up, the screen shows `status`, `service`, `environment`, and the request ID returned in the response header. Use **Run check** after stopping or restarting FastAPI to observe the unavailable and recovery states. Health is a process liveness check. The version endpoint separately reports the application version and API major version.

## Configuration

| File | Variable | Meaning |
| --- | --- | --- |
| `frontend/.env.local` | `BACKEND_API_URL` | Server-only origin. Default is `http://127.0.0.1:8002`. Supply an HTTP(S) origin without an API path, query, or credentials. |
| `frontend/.env.local` | `BACKEND_REQUEST_TIMEOUT_MS` | Complete request timeout, including response body, in milliseconds. Default is `3000`, valid range `100–30000`. |
| `frontend/.env.local` | `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Reserved for the public Supabase project URL and publishable key. Next.js may send any variable with this prefix to the browser. |
| `backend/.env` | `APP_ENV`, `APP_VERSION`, `LOG_LEVEL` | Environment label, app release version, and minimum request log level. Defaults are `development`, `0.1.0`, and `INFO`. |
| `backend/.env` | `CORS_ORIGINS` | Optional JSON array of exact browser origins. Development defaults to the two loopback origins on port 3000. Test, staging, and production use an empty list by default. |
| `backend/.env` | `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | Supabase project origin for Phase 6 JWT verification and an optional publishable key. Keep privileged credentials out of frontend configuration. |
| `backend/.env` | `DATABASE_URL`, `GROQ_API_KEY`, `STRIPE_TEST_SECRET_KEY`, `STRIPE_TEST_WEBHOOK_SECRET`, `MLFLOW_TRACKING_URI` | Reserved server configuration. `DATABASE_URL` holds the PostgreSQL connection URL and its credentials. Empty values are accepted in Phase 1. |

Restart the affected service after changing its environment. Both services also work from their own directories without copied environment files. To use a different API port, change the Uvicorn option and `BACKEND_API_URL` together. For a different web port and direct browser access to FastAPI, add the matching origin to `CORS_ORIGINS`.

## Local checks

Use a separate terminal at the repository root. Stop the frontend dev server before building so that dev and build output are serialized.

```powershell
Set-Location backend
uv run --locked pytest
Set-Location ..\frontend
npm.cmd run format:check
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
Set-Location ..
```

With both servers running, use `uv run --no-project --python 3.11.18 python tests/check_running_services.py` from the repository root to verify HTTP connectivity end to end. You can run the static checks and backend tests together with the PowerShell script `./scripts/check.ps1`.

## Optional Docker Compose

With Docker and the Compose plugin available, run these commands from the repository root.

```powershell
docker compose -f infrastructure/compose.yaml up --build
# After checking the app, stop the stack in another terminal.
docker compose -f infrastructure/compose.yaml down
```

Compose serves the same URLs shown in the [README](../README.md). It builds a Next.js production bundle and an API image, waits for API liveness, and supplies the internal Docker API hostname to Next.js. Restart or rebuild the affected container after code changes. Use the native commands above for live reload.
