# Phase 1 learning guide

## Follow one request

1. Next.js maps `frontend/src/app/(development)/page.tsx` to `/`. Parentheses create a route group without changing the URL. The root layout supplies the theme provider and global design tokens.
2. The page renders its shell. The async `HealthPanel` runs on the server, while React's Suspense boundary can show a loading state. **Run check** uses `router.refresh()` to request fresh server-rendered data.
3. The server-only API client reads `BACKEND_API_URL` and the request timeout. It sends an uncached `GET /api/v1/health` and validates the decoded JSON.
4. Uvicorn serves the FastAPI application returned by `create_app`. The router calls a system service, which creates a Pydantic response. Middleware generates a request ID, records elapsed time, and adds the ID to the response.
5. Next.js displays the returned JSON and request ID. A timeout, unsuccessful status, invalid response, or connection failure produces a readable unavailable state. Find the ID in the FastAPI request log to trace the call.

## How the pieces fit

**Monorepo.** One Git repository holds the frontend, backend, tests, and documentation. Each app keeps its own environment and dependency lockfile. An API contract and the frontend that consumes it can be reviewed in the same change.

**Next.js and TypeScript.** Next.js combines routing, server rendering, browser components, and asset compilation. Files in App Router define URLs and nested layouts. Components run on the server by default here. The refresh and theme controls declare `"use client"` to handle browser interaction. Strict TypeScript checks assumptions about missing values and function arguments during development. The API client's runtime guard handles unexpected network data.

**FastAPI, REST, and versioning.** FastAPI maps HTTP methods and URLs to Python functions, validates input, and generates OpenAPI documentation. REST-style routes use methods to express intent and status codes to report outcomes. Health and version are read-only resources, so both use `GET`. The `v1` path identifies a contract generation. The app can change release versions within that generation as long as clients remain compatible. Open Swagger UI to try both calls and inspect their schemas.

**Pydantic.** Pydantic models validate Python data and describe its expected shape. Pydantic Settings loads and validates configuration. Look at how it checks `APP_ENV` against supported values and normalizes CORS origins. Request validation errors give field locations and validation types without exposing submitted values.

**Environment variables and virtual environments.** Environment variables let the same code use different settings across machines. Example files document the available names. The `NEXT_PUBLIC_` prefix marks values Next.js may send to browser code. The health client's settings stay on the server. Python's `.venv` isolates the interpreter and installed packages. Activation changes the shell's executable lookup, while `uv run` uses the environment directly.

**Dependency management.** A manifest identifies libraries and runtime requirements. A lockfile records the resolved graph, including dependencies of dependencies. `npm ci` and `uv sync --locked` reproduce those choices. When adding a dependency, review both files. Future ML and visualization packages will arrive when their features need them.

**CORS.** An origin consists of a scheme, hostname, and port. A browser checks whether a destination allows JavaScript from another origin to read its response. Some requests begin with an `OPTIONS` preflight. FastAPI allows configured exact origins and GET requests in this phase. The server-to-server request from Next.js is outside browser CORS enforcement. Authorization will separately enforce access to organization data.

**Testing.** Pytest constructs the API in-process to check health, version, errors, CORS, and configuration. The top-level smoke test compares the two running services' actual payloads. Prettier checks formatting, ESLint checks code and framework rules, TypeScript checks types, and the build verifies that Next.js can bundle the production app.

**Git and CI/CD.** Git records commits and lets people review branch changes. `.gitignore` keeps local secrets and generated files out of the recorded history. Continuous integration runs checks when changes are pushed or reviewed. Continuous delivery or deployment moves verified code toward release. This workflow ends after CI checks.

## Important files to inspect

| File or folder | What it teaches |
| --- | --- |
| `frontend/src/app/(development)/page.tsx`, `app/layout.tsx`, `app/globals.css` | Route entry, app-wide layout, Suspense, dynamic rendering, and typography, spacing, timing, breakpoint, and theme tokens. |
| `frontend/src/components/diagnostics/`, `components/layout/` | Async rendering, retries, loading and unavailable states, and theme persistence. |
| `frontend/src/components/ui/button.tsx`, `lib/utils.ts` | Source-owned shadcn/ui primitive, button variants, and Tailwind class merging. |
| `frontend/src/lib/api/client.ts`, `types/api.ts` | Server-only fetch, typed contracts, runtime validation, and standardized errors. |
| `frontend/tsconfig.json`, `eslint.config.mjs`, `.prettierrc.json`, `.prettierignore` | Strict types, framework linting, format rules, and generated-file exclusions. |
| `frontend/next.config.ts`, `postcss.config.mjs`, `components.json` | Standalone bundle configuration, Tailwind compilation, and shadcn/ui source paths. |
| `frontend/package.json`, `package-lock.json` | App scripts, selected versions, and resolved npm dependency graph. |
| `backend/retainiq/main.py` | Application factory, routing prefix, middleware, and OpenAPI metadata. |
| `backend/retainiq/api/system.py`, `services/system.py`, `schemas/health.py` | HTTP routing, service results, and response models. |
| `backend/retainiq/core/config.py`, `core/logging.py` | Settings validation and JSON logging. |
| `backend/retainiq/api/errors.py`, `middleware/requests.py` | Error envelopes, field-error scrubbing, timing, and request IDs. |
| `backend/retainiq/auth/`, `db/`, `ml/` | Placement and responsibilities for future integration modules. |
| `backend/pyproject.toml`, `uv.lock`, `.python-version` | Python version, package versions, reproducible installations, and test discovery. |
| `backend/tests/`, `tests/check_running_services.py` | In-process API tests and a full HTTP smoke test. |
| Both app `.env.example` files, `.gitignore`, `.gitattributes` | Safe configuration templates, local file exclusions, and consistent line endings across Windows and Linux. |
| Both `Dockerfile` and `.dockerignore` pairs, `infrastructure/compose.yaml` | Container builds, file exclusions, internal service names, and startup ordering. |
| `scripts/check.ps1`, `.github/workflows/ci.yml` | Repeated developer checks and CI orchestration. |
| `README.md`, `AGENTS.md`, `ARCHITECTURE.md`, `ROADMAP.md`, `DEVELOPMENT_LOG.md` | The project entry point, permanent rules, system design, release sequence, and verification history. |

Try stopping FastAPI and running the health check, then restart it and retry. Compare the ID shown in the browser with the API completion record. See the [setup guide](../SETUP_GUIDE.md) for the commands.
