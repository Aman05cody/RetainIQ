# RetainIQ

**AI Customer Intelligence & Retention Platform**  
*Customer Intelligence, Reimagined.*

RetainIQ provides a Next.js marketing site, a public benchmark preview, and a versioned FastAPI platform for tenant-scoped customer, prediction, analytics and reporting workflows. The demo uses the IBM Telco benchmark and the trained artifacts from Phases 4 and 5.

| Local service | URL |
| --- | --- |
| Public website | http://localhost:3000 |
| Benchmark demo | http://localhost:3000/demo |
| Development diagnostics | http://localhost:3000/diagnostics |
| API health | http://127.0.0.1:8002/api/v1/health |
| API version | http://127.0.0.1:8002/api/v1/version |
| Swagger UI | http://127.0.0.1:8002/docs |
| OpenAPI document | http://127.0.0.1:8002/openapi.json |

- [Set up and run on Windows](docs/SETUP_GUIDE.md)
- [Repository and file structure](docs/PROJECT_STRUCTURE.md)
- [Technology stack and dependency policy](docs/TECH_STACK.md)
- [Phase 1 learning guide](docs/learning/PHASE_01_FOUNDATION.md)
- [Phase 2 dataset, ETL, and SQL](docs/ETL_PIPELINE.md) · [Measured quality report](docs/DATA_QUALITY_REPORT.md) · [Phase 2 learning guide](docs/learning/PHASE_02_DATA_ENGINEERING.md)
- [Product specification](PROJECT_SPEC.md) · [Architecture](ARCHITECTURE.md) · [Roadmap](ROADMAP.md) · [Development log](DEVELOPMENT_LOG.md)

The [Phase 8 application guide](docs/learning/PHASE_08_ENTERPRISE_APPLICATION.md) covers the benchmark dashboard at `/dashboard`, private sign-in at `/workspace-login`, installation, and Copilot evaluation.

## Platform and verified scope

RetainIQ organizes tenant-scoped imports, calibrated churn estimates, SHAP explanations and retention scenario analysis in the same workspace. The benchmark route is read-only. Private settings include owner-managed roles and invitations, retention assumptions, a preferred dataset quality report, and Copilot privacy controls. Billing is a separately configured Stripe test workflow. The BI kit uses governed snapshots and versioned exports.

```mermaid
flowchart LR
  B[Browser] --> N[Next.js workspace and public site]
  N --> A[FastAPI with scoped requests]
  A --> P[PostgreSQL and row-level policies]
  A --> M[CPU inference and frozen artifacts]
  P --> W[Background import and report worker]
  N --> S[Supabase Auth]
  N --> G[Groq evidence ordering]
  P --> I[Governed Power BI exports]
```

The benchmark holdout for model `4fd18808f1e672d0` measured **ROC AUC 0.8522**, **average precision 0.6619**, and **Brier score 0.1339**. The dataset describes 7,043 snapshot records and carries no verified prediction horizon or currency. Observed outcomes, model propensities, exposure proxies and hypothetical retained value are labeled separately. The application does not infer treatment effects or claim measured commercial improvements.

- [Windows startup, deployment and recovery](docs/DEPLOYMENT.md)
- [SaaS setup, hosted Auth and Stripe test requirements](docs/learning/PHASE_09_SAAS_OPERATIONS.md)
- [Power BI model, DAX and report setup](powerbi/README.md)
- [Model lifecycle, drift and retraining](docs/learning/PHASE_09_MLOPS.md)
- [Phase 9 checkpoint and verification record](docs/PHASE_09_PROGRESS.md)
- [Final acceptance and verification](docs/FINAL_ACCEPTANCE_REPORT.md) · [Known limitations](docs/KNOWN_LIMITATIONS.md)
- [Release checklist](docs/RELEASE_CHECKLIST.md)
- [RetainIQ project handbook](docs/learning/RETAINIQ_HANDBOOK.md) · [34 lectures](docs/learning/course/README.md) · [12-week learning plan](docs/learning/TWELVE_WEEK_PLAN.md)
- [Contribution guide](CONTRIBUTING.md) · [Security](SECURITY.md) · [License notes](LICENSES.md)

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
