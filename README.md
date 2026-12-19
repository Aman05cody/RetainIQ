# RetainIQ

**AI Customer Intelligence & Retention Platform**

RetainIQ helps subscription teams review churn risk, understand model predictions, and explore how contact budgets could be allocated. Its public demo uses the labeled IBM Telco Customer Churn benchmark.

**[Explore the live demo](https://retain-iq-three.vercel.app/demo)** · **[Open the dashboard](https://retain-iq-three.vercel.app/dashboard)** · [API readiness](https://retainiq-api-5o8t.onrender.com/api/v1/health/ready)

![RetainIQ production dashboard showing 7,043 benchmark customers](docs/assets/release/screenshots/dashboard.webp)

[Production screenshot gallery](docs/assets/release/screenshots/README.md)

## What the benchmark shows

- **7,043 customers**, with **1,869 observed churns (26.54%)**.
- Churn propensity estimates, SHAP attributions, and fitted K-Means segments with a 3D PCA map.
- Exposure measured as listing charges weighted by estimated propensity. The source does not establish currency or a forward prediction horizon.
- Retention scenarios based on explicit cost, capacity and effectiveness assumptions. The resulting amounts are hypothetical.
- A read-only Copilot that retrieves workspace-scoped analytics. A configured Groq provider can reorder evidence. The public demo can answer supported questions using the evidence directly.

## Architecture

```mermaid
flowchart TD
  B[Browser] --> N[Vercel Hobby / Next.js]
  N -->|Server-side HTTPS| A[Render Free / FastAPI]
  A -->|Verified TLS and row-level policies| P[Supabase PostgreSQL]
  P --> M[Private frozen artifact archive]
  P --> R[Versioned benchmark BI run]
  N -. optional .-> G[Groq evidence ordering]
```

The frontend uses Next.js App Router, React, TypeScript, Tailwind CSS, Recharts, Three.js, React Three Fiber, GSAP and Motion. The backend uses Python 3.11, FastAPI, Pydantic, psycopg, pandas and NumPy. scikit-learn, XGBoost and LightGBM are used for candidate evaluation, with SHAP for explanations and MLflow for experiment tracking. PostgreSQL, Supabase Auth, SQL views, and Power BI support workspace and analytics workflows. Docker and GitHub Actions support reproducible builds and checks.

## Data and machine learning

The ETL validates the schema and hashes, normalizes IBM categories, and records a scoped import and observed outcomes. The modeling pipeline uses disjoint training, validation and test cohorts. Candidate models are compared on ranking and calibration with learned preprocessing inside the training pipeline. The deployed churn version is `cc7d3bcbc7b4324a`, paired with segmentation version `bd2c855bc80f1216`.

| Held-out metric | Result |
| --- | ---: |
| ROC AUC | 0.8522 |
| Average precision | 0.6619 |
| Brier score | 0.1339 |
| Precision | 0.5592 |
| Recall | 0.7326 |
| F1 | 0.6343 |

The holdout has 1,409 rows. Hosted BI describes the full benchmark and reconciles 18 SQL rollups against Python for run `6da9f510-e350-467a-ac80-0fbd9da496ad`. K-Means uses the full transformed feature space. The map displays the first three fitted principal components. SHAP shows signed feature contributions to the model output relative to its baseline.

## API, security and deployment

FastAPI serves versioned `/api/v1` endpoints. Dedicated database roles, transaction-local identity, tenant-scoped joins and row-level security protect workspace data. Private model bundles are restored from Supabase on startup and verified against the archive hash and individual manifests.

| Environment variable | Purpose |
| --- | --- |
| `BACKEND_API_URL` | Next.js server API origin |
| `BACKEND_REQUEST_TIMEOUT_MS` | Server request deadline, up to 30,000 ms |
| `SITE_ORIGIN` | Canonical frontend HTTPS origin |
| `API_DATABASE_URL` | Backend-only TLS PostgreSQL connection |
| `MODEL_VERSION`, `SEGMENTATION_VERSION`, `ARTIFACT_ARCHIVE_SHA256` | Frozen runtime artifact pins |
| `DEMO_ORG_ID`, `DEMO_ACTOR_ID`, `DEMO_RUN_ID` | Scoped read-only benchmark selector |
| `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | Private account integration, when configured |
| `GROQ_API_KEY` | Optional, server-side provider for public Copilot ordering |

Vercel builds the `frontend` directory from `main` with Node.js 24, `npm ci` and `npm run build`. Render builds the backend Dockerfile from the repository root. Deployments use existing Supabase infrastructure. The hosted public demo has private Auth unconfigured and the worker disabled, so private workspace onboarding, imports, and generated report exports are outside the verified hosted scope. Billing is a separate test-mode workflow.

Render Free can sleep after inactivity. A measured wake-up took approximately 66 seconds, longer than the frontend request deadline. The dashboard offers a retry when the backend is unavailable. A sustained-load SLO, verified private account and report workflows, and model monitoring with matured labels remain future work.

## Run locally and verify

Follow the [Windows setup guide](docs/SETUP_GUIDE.md) for PostgreSQL and PowerShell, and the [deployment guide](docs/DEPLOYMENT.md) for the API and frontend settings. Install backend dependencies with the locked `uv` workflow. Use `npm ci` in `frontend` and run `npm run dev` for development. [API reference](docs/API_REFERENCE.md) · [CI and release checks](docs/RELEASE_CHECKLIST.md) · [Security](SECURITY.md)

## Further reading

- [Project specification](PROJECT_SPEC.md) · [Architecture](ARCHITECTURE.md) · [Development log](DEVELOPMENT_LOG.md)
- [Learning handbook and course](docs/learning/RETAINIQ_HANDBOOK.md) · [34 lectures](docs/learning/course/README.md)
- [Power BI](powerbi/README.md) · [License notes](LICENSES.md)

## Phase 3 analysis

Use the [Phase 3 learning and setup guide](docs/learning/PHASE_03_DATA_SCIENCE.md) to reproduce the [measured EDA report](docs/EDA_REPORT.md), execute the eight notebooks, and verify PostgreSQL and Pandas agreement.

## Phase 4 benchmark machine learning

The [training guide](docs/MODEL_TRAINING.md) reproduces model comparison, calibration, threshold search, held-out results, MLflow and notebooks 09–15. The [model card](docs/MODEL_CARD.md) documents supported scope, evidence and production limitations.

## Phase 5 benchmark business intelligence

Run the [Phase 5 workflow](docs/learning/PHASE_05_BUSINESS_INTELLIGENCE.md) for customer segmentation, PCA maps, priority scenarios, Customer 360 and scoped Power BI exports. See the [computed portfolio report](docs/BUSINESS_INTELLIGENCE_REPORT.md).

## Phase 6 backend integration

Use the [Windows startup and learning guide](docs/learning/PHASE_06_BACKEND_ENGINEERING.md), [API reference](docs/API_REFERENCE.md), [backend architecture](docs/BACKEND_ARCHITECTURE.md) and [performance measurements](docs/API_PERFORMANCE.md).

## Phase 7 public website

Read the [creative frontend and Windows guide](docs/learning/PHASE_07_CREATIVE_FRONTEND.md), [brand guidelines](docs/BRAND_GUIDELINES.md), [frontend architecture](docs/FRONTEND_ARCHITECTURE.md) and [measured browser performance](docs/FRONTEND_PERFORMANCE.md).
