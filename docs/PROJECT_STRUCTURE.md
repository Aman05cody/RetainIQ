# Project structure

```text
RetainIQ/
├── .github/workflows/ci.yml
├── analytics/sql/               Import-scoped SQL analytics
├── backend/
│   ├── retainiq/
│   │   ├── api/                 HTTP routes and the error contract
│   │   ├── auth/, db/, ml/      Integration boundaries for later phases
│   │   ├── core/                Settings and JSON log configuration
│   │   ├── data/                Pinned schema, data CLI, ETL and export
│   │   ├── middleware/          Request IDs and completion logs
│   │   ├── schemas/             Pydantic response contracts
│   │   ├── services/            System health and version logic
│   │   └── main.py              FastAPI application factory
│   ├── tests/                   Pytest API and environment checks
│   ├── .env.example
│   ├── .python-version
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── uv.lock
├── data/                        Raw, interim, processed, sample and reports
│   ├── processed/
│   └── raw/
├── docs/
│   ├── learning/PHASE_01_FOUNDATION.md
│   ├── PROJECT_STRUCTURE.md
│   ├── SETUP_GUIDE.md
│   └── TECH_STACK.md
├── frontend/
│   ├── src/
│   │   ├── app/                 Layout, styles, development and future routes
│   │   ├── components/          Diagnostic, layout, and shadcn/ui components
│   │   ├── hooks/               Shared client-state conventions
│   │   ├── lib/                 Server-only API client and class helper
│   │   └── types/               API types
│   ├── .env.example
│   ├── components.json
│   ├── Dockerfile
│   ├── eslint.config.mjs
│   ├── next.config.ts
│   ├── package.json
│   ├── package-lock.json
│   ├── postcss.config.mjs
│   └── tsconfig.json
├── infrastructure/compose.yaml
├── infrastructure/data.compose.yaml
├── ml/
├── notebooks/
├── powerbi/
├── scripts/check.ps1
├── supabase/                    PostgreSQL migrations and local bootstrap
├── tests/check_running_services.py
├── AGENTS.md
├── ARCHITECTURE.md
├── DEVELOPMENT_LOG.md
├── PROJECT_SPEC.md
├── README.md
└── ROADMAP.md
```

## Placement rules

- Keep page components, loading and error boundaries, and nested layouts under `frontend/src/app`. Route groups such as `(development)`, `(marketing)`, `(auth)`, and `(app)` organize routes without adding a URL segment. Shared components live under `components`, shared hooks under `hooks`, server-side API clients under `lib/api`, and wire types under `types`.
- The Phase 2 dataset CLI and database integration live in `backend/retainiq/data`. SQL migrations and local schema setup live under `supabase/`. Reserve `backend/retainiq/db` for future request-scoped adapters, `backend/retainiq/auth` for authorization, and `backend/retainiq/ml` for model orchestration.
- Use `ml/` for reproducible training and inference pipelines, `notebooks/` to explore and teach, and `powerbi/` for BI imports and reconciliation. Use `data/raw` and `data/processed` as local storage locations governed by their README files.
- Keep app-specific tests with the relevant app. Put checks requiring both running services in top-level `tests/`. Put reproducible engineering entry points in `scripts/` and environment topology in `infrastructure/`.
