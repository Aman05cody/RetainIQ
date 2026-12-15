# RetainIQ development log

## 2026-12-12 · Phase 0 · Planning

### Completed work

Defined product users, acceptance criteria for all 18 capabilities, visual direction, data rules, the proposed system design, and the implementation sequence. Recorded the permanent engineering and educational requirements.

### Changed files

| File | Change |
| --- | --- |
| [PROJECT_SPEC.md](PROJECT_SPEC.md) | Product definition and feature acceptance criteria. |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Proposed system design, tenancy, data and API contracts, ML methods, and verification plan. |
| [ROADMAP.md](ROADMAP.md) | Ordered phases, scope, exit criteria, and pending decisions. |
| [AGENTS.md](AGENTS.md) | Permanent project instructions. |
| [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) | Initial planning entry. |

### Commands and verification

- Used `pwd`, `ls`, and `rg --files` to inspect the workspace before creating the standalone project folder.
- Used `mkdir` and Python 3 to create and write the five Markdown files.
- Used a Python 3 documentation check to read all five files, resolve relative Markdown links, and confirm all 18 feature IDs map to the roadmap. Used `wc -l` to confirm the written files.
- Application tests are deferred to implementation phases. Phase 0 contains documentation only.

### Known limitations and remaining work

The architecture is proposed. The initial 30-day churn horizon, Stripe test mode, and Power BI import approach are planning choices. Confirm customer data provenance and label semantics before training. Service tiers, operating thresholds, licensing, performance targets, and production deployment remain open. No application, infrastructure, or model has been created. Phase 1 awaits the owner's instruction.

## 2026-12-12 · Phase 1 · Engineering foundation

### Completed work

- Initialized a local Git monorepo in `RetainIQ/`. Followed the Phase 1 directory and API prefix requirements and carried the site and workspace features into a follow-on scope in the roadmap.
- Built a themeable Next.js development screen with shadcn/ui and a typed server-only diagnostic request. The screen displays the live health JSON and request ID with loading, timeout, unavailable, and retry behavior.
- Built the modular FastAPI service with environment validation, CORS policy, versioned health and version routes, OpenAPI documentation, sanitized errors, and structured request logs.
- Added reproducible npm and uv lockfiles, optional container builds, local system checks, and Linux and Windows GitHub Actions jobs. Documented setup, architecture, file placement, toolchain, and learning material.

### Changed files

| Paths | Change |
| --- | --- |
| `frontend/` | App Router, design tokens, API client, diagnostics and theme components, route-group guides, dependency and quality configuration, and standalone Docker build. |
| `backend/` | App factory, configuration, middleware, routes, schemas, services, fourteen tests, Python version and lockfile, and Docker build. |
| `data/`, `ml/`, `notebooks/`, `powerbi/` | Placement and data handling guides. |
| `infrastructure/compose.yaml`, `scripts/check.ps1`, `tests/check_running_services.py`, `.github/workflows/ci.yml` | Local containers, Windows check script, HTTP smoke test, and CI. |
| `.gitignore`, `.gitattributes`, `README.md`, `AGENTS.md`, `ARCHITECTURE.md`, `ROADMAP.md`, `docs/`, `DEVELOPMENT_LOG.md` | Version control rules, current scope, setup instructions, and education. |

### Commands and results

| Check | Result |
| --- | --- |
| `git init -b main`, `git check-ignore` | Standalone local repository initialized. Real environment files, generated output, and local data ignored. Both example files are eligible for version control. |
| `uv python install --no-bin 3.11`, `uv lock`, `uv sync --locked`, `uv run --locked pytest` | Verified with Python 3.11.18. All 14 tests passed. Switched to the Starlette-supported httpx2 test client dependency after the initial run reported the httpx deprecation. |
| `npm ci`, `npm run format:check`, `npm run lint`, `npm run typecheck`, `npm run build` | All passed on Node 24.22.3 and npm 11.19.1. The current Next.js plugin set rejects ESLint 10 in its peer graph, so the project uses ESLint 9.39.4. |
| `uvicorn retainiq.main:create_app --factory`, `npm run dev`, `npm run start`, `python tests/check_running_services.py` | Both native services started. The live frontend panel matched the API payload in development and production. |
| Headless Chromium via Playwright | Confirmed loading, real payload and request ID, mobile-width layout, saved theme, HTTP 503, invalid payload, timeout, connection refusal, and retry recovery. |
| `docker compose -f infrastructure/compose.yaml config --quiet`, `docker build --secret …`, `docker compose up -d --wait`, `python tests/check_running_services.py`, `docker compose down` | Compose configuration, both image builds, startup, live health, and teardown passed. Temporary build files mounted the Cloud proxy CA and the verification stack used alternate host ports. The standalone web image reduced disk usage, and explicit backend source ownership fixed non-root startup with restricted workspace file permissions. |
| Python documentation and environment-template checks | All relative Markdown links and F01–F18 roadmap mappings passed. The example backend environment loaded without credentials. |

### Known limitations and remaining work

Windows commands and CI jobs are documented and configured. This session ran on Linux and did not execute Windows or GitHub-hosted runners. API health currently checks FastAPI process liveness. Marketing, authentication, database tenancy, and ML are scheduled for future authorized work. Before Phase 2 tenant data becomes accessible, establish the workspace authorization layer and verify database and storage isolation.

## 2026-12-12 · Phase 2 · Data engineering, dataset and SQL

### Completed work

- Compared IBM Telco, UCI Iranian Churn and KKBox. Pinned the IBM publisher commit and source SHA-256 and acquired the original CSV.
- Built deterministic CSV validation and Pandas/NumPy cleaning, version manifests, record-ordinal rejection logs and measured Markdown and JSON quality reports. The benchmark yielded 7,043 accepted rows, 21 columns, zero duplicate or rejected rows, and 11 preserved missing total charges at zero tenure.
- Created PostgreSQL migrations with scoped relational constraints, active membership RLS, a dedicated demo login path, separate observed outcomes and prediction tables, and security-invoker analytics views.
- Loaded the data as the limited operator and confirmed that repeating the import returned the same import ID. Produced five Power BI CSVs and a checksum manifest. The future prediction fact contains a header and zero records.
- Added SQL and learning documentation. The source had 1,869 Yes and 5,174 No labels. PostgreSQL reconciled the 26.54% cross-sectional observed proportion and 139,130.85 source charge units associated with observed churn.

### Changed files

| Paths | Change |
| --- | --- |
| `backend/retainiq/data/`, `backend/pyproject.toml`, `backend/uv.lock`, `backend/.env.example` | Pinned schema, acquisition, validation, CLI, transactional loader, export, and optional dependencies. |
| `supabase/migrations/`, `supabase/local/`, `infrastructure/data.compose.yaml` | Versioned PostgreSQL DDL, RLS, local role/bootstrap scripts and optional container configuration. |
| `analytics/sql/`, `powerbi/README.md` | Governed reporting queries, descriptive measures and BI shape. |
| `backend/tests/test_data_*.py`, `.github/workflows/ci.yml` | Validation and real PostgreSQL tests plus CI coverage of the data group. |
| `.gitignore`, `data/*/README.md`, `README.md`, `AGENTS.md`, `ARCHITECTURE.md`, `ROADMAP.md`, backend database guide, and `docs/` | Data exclusions, phase boundary, architecture, operations and educational guides. |

### Commands and results

| Check | Result |
| --- | --- |
| Publisher file checks, `retainiq.data.cli acquire`, `prepare`, SHA-256 checks | Source and processed files verified. Repeated preparation preserved the published bytes and reproduced the processed checksum. |
| PostgreSQL 16.2 local bootstrap and migrations | Passed on a native loopback verification server. The optional Compose configuration parsed. Container startup hit the Cloud environment's Docker storage limit, so database execution moved to native PostgreSQL. |
| `retainiq.data.cli load` twice and `export` | First import committed 7,043 rows. Second returned `already_imported`. Five scoped CSVs and a checksum manifest generated. |
| `psql -v ON_ERROR_STOP=1` against `analytics/sql/*.sql` | All SQL files executed on the IBM import. Replaced a slow per-row average query with an equivalent single grouped subquery and join, then reran the collection. |
| `uv run --locked --group data pytest` | 25 passed, including 14 existing API tests, six data pipeline tests and five live PostgreSQL tests. |
| `npm run format:check`, `npm run lint`, `npm run typecheck`, `npm run build`, `python tests/check_running_services.py` | Existing frontend checks passed and the running frontend still matched the FastAPI health response. |

### Known limitations and remaining work

The benchmark has unknown real-world provenance, no record-level observation dates, no currency codes and no verified forward churn horizon. Keep business claims descriptive. Hosted Supabase provisioning, workspace login, Power BI Desktop authoring and private-data intake remain follow-on work. Phase 3 temporal validation requires authorized dated features and outcomes with a documented risk cohort and label window. Windows setup was documented and the execution environment used Linux.

## 2026-12-12 · Phase 3 · Exploratory analysis and statistical intelligence

### Completed work

- Verified the original and processed Phase 2 hashes. Built full-benchmark descriptive profiles, data diagnostics, customer and charge analytics, five Holm-adjusted tests, and evidence-backed business investigation records.
- Reconciled results against the matching PostgreSQL import using Phase 2 security-invoker views and its scoped operator.
- Persisted the stratified 4,225 / 1,409 / 1,409 train / validation / test assignments and lineage. Profiled predefined candidates only on training rows. Adjusted the roadmap to reflect this phase and Phase 4 model work.
- Produced eight source and eight executed notebooks, eight aggregate PNGs, one offline Plotly chart, Markdown and JSON reports, and learner documentation.

### Main files

| Paths | Change |
| --- | --- |
| `backend/retainiq/analysis/` | Verified data loading, split logic, descriptive and statistical helpers, deterministic feature candidates, database reconciliation, insight service, visualization and execution commands. |
| `backend/pyproject.toml`, `backend/uv.lock`, `.github/workflows/ci.yml`, `backend/tests/test_analysis.py` | Optional locked analysis environment and regression coverage. |
| `notebooks/`, `docs/`, `README.md`, `ARCHITECTURE.md`, `ROADMAP.md` | Executable lessons, measured report snapshot, analysis and prevention guides, and revised phase plan. |

### Commands and verification

| Command or check | Result |
| --- | --- |
| `uv sync --locked --group data --group analysis` | Reproducible Python 3.11 environment resolved and installed. |
| `python -m retainiq.analysis.report --import-id …` | Verified input, regenerated reports and figures, and matched the live PostgreSQL import on portfolio metrics and contract, internet, and payment categories. The report generated repeatably in a separate test directory. |
| `python -m retainiq.analysis.notebooks` | All eight notebooks executed in separate kernels. |
| `uv run --locked --group data --group analysis pytest` | 31 passed, including six Phase 3 tests and all 25 Phase 1–2 tests. Seaborn emitted pending Matplotlib orientation deprecation warnings during boxplot generation. |
| Frontend format check, lint, type check, build and live health smoke test | All passed. |

### Limitations and follow-on work

Full-benchmark hypotheses are exploratory. The cross-sectional cohort has unknown sampling and no verified source dates, currency, feature cutoff, or forward outcome horizon. The deterministic candidate set remains provisional. Phase 4 can fit benchmark models on the reserved development partitions with the documented caveats. Production validation needs dated features and matured outcomes. Verification ran on Linux. The Windows commands are documented for local reproduction.

## 2026-12-13 · Phase 4 · Machine learning and explainability

### Completed work

- Verified the Phase 3 split membership and data hashes. Subdivided its validation set into 704 calibration-fit and 705 decision-validation customers. The five-fold search fit preprocessing on the 4,225 training records and froze the selected bundle before scoring 1,409 final test records.
- Compared prior dummy, logistic regression, random forest, XGBoost CPU and LightGBM, including controlled weighting and baseline-versus-engineered profiles. The selected unweighted logistic model used engineered features, C = 1.0, and an L2 mix. Raw probability had the lowest validation Brier among the selected model's compared maps. Balanced F1 froze a 0.340202 cutoff.
- Persisted `4fd18808f1e672d0` with report, score maps and threshold configuration, ten charts, feature schema, artifact checksums and real validation examples. Held-out ROC-AUC was 0.8522, AP 0.6619, Brier 0.1339 and F1 0.6343. Grouped SHAP reconstructed raw log-odds within 1.78e-15 on the reported sample.
- Implemented single, batch, risk tiers, optional SHAP, and constraint-checked what-if inference through Python and a JSON CLI. Logged the local MLflow parent `f7575c5f1bee4dbca0f32eeacba7a236` and five candidate runs.

### Changed files

| Paths | Change |
| --- | --- |
| `ml/` | Data/split verification, models, calibration, metrics, selection, threshold policies, artifact registry, CPU training, tracking, inference, SHAP, charts and ML tests. |
| `backend/pyproject.toml`, `backend/uv.lock` | Optional modeling dependency group including CPU XGBoost, LightGBM, SHAP and MLflow skinny. |
| `notebooks/09_*` through `notebooks/15_*`, `backend/retainiq/analysis/notebooks.py` | Seven clean-kernel lessons and shared runner for both phases. |
| `docs/ML_ARCHITECTURE.md`, `docs/MODEL_*.md`, `docs/PROBABILITY_CALIBRATION.md`, `docs/THRESHOLD_OPTIMIZATION.md`, `docs/EXPLAINABLE_AI.md`, `docs/MLFLOW_GUIDE.md`, `docs/learning/PHASE_04_MACHINE_LEARNING.md` | Design, measured evaluation, model card, Windows commands and educational notes. |

### Commands and results

| Check | Result |
| --- | --- |
| `uv sync --locked --group data --group analysis --group modeling` | Resolved and installed the locked CPU environment. |
| `python -m ml.train` | Completed all five families, five folds per trial, calibration, selection, test evaluation, SHAP and local tracking. 240.82 seconds before tracking in the shared Linux environment. |
| `python -m pytest backend/tests` and `python -m pytest ml/tests` | 31 existing backend tests with local PostgreSQL and seven ML tests passed. |
| `python -m retainiq.analysis.notebooks --phase 3` and `--phase 4` | Eight Phase 3 and seven Phase 4 notebooks executed in isolated kernels. Added one bounded retry for a transient notebook-kernel startup timeout and rechecked both phases. |
| `python -m ml --version … --input …` | Verified single, batch and what-if CLI calls. |
| Frontend formatter, linter, type check, production build and live health smoke | Passed. |

### Limitations

The benchmark cannot establish a time-specific churn prediction, an intervention effect, or financial exposure. Fairness diagnostics showed a higher false-positive rate and calibration error in the senior group. Windows amd64 wheels are locked but Windows execution was not verified. The local MLflow file store is supported through an explicit compatibility opt-in and emits a deprecation notice. The optional full tracking UI launch is documented and was not exercised.

## 2026-12-13 · Phase 5 · Business intelligence, segmentation and retention

### Completed work

- Verified the Phase 4 bundle and reproduced its saved example score. Fit weighted clustering and PCA on the 4,225-record training reference with supervised outcomes, identifiers, demographic values and scores excluded. Profiled all 7,043 benchmark records after assignment.
- Evaluated five K-Means counts, six hierarchical configurations and six DBSCAN settings. Selected two segments with silhouette 0.3589 and mean resampled ARI 0.9878. The first three PCA components explain 89.55% of weighted feature variance. Saved the segmentation transform as `e598080f5b3b8fa7`.
- Built charge tiers and percentiles, portfolio and grouped exposure, risk–value quadrants, review rankings, evidence-based recommendations, budget sensitivity, and Customer 360 with model what-if comparisons. The propensity-weighted charge exposure was 141,203.03 source units. All scenario assumptions and unknown data fields are explicit.
- Published the immutable PostgreSQL benchmark run `ec729888-725d-4f52-887a-aee720780f9e`. Verified retry reuse, an authorized SQL/Python match across 18 rollups, and one-run ranking and concentration. Preserved the separate horizon-specific prediction schema.
- Generated benchmark JSON and Markdown, 15 PNGs and an offline Plotly 3D file, a 1,500-point JSON sample and a full 7,043-row pseudonymous projection, 10 Power BI CSVs with checksums, and seven educational notebooks.

### Changed files

| Paths | Change |
| --- | --- |
| `analytics/bi/` | Contracts, mixed feature training, metrics, ranking, scenario, maps, Customer 360, reports, export, persistence and tests. |
| `supabase/migrations/20261213000100_benchmark_intelligence.sql`, `analytics/sql/phase5/`, `backend/tests/test_bi_database.py` | Benchmark run tables, tenant policies, views, SQL examples and synthetic PostgreSQL integration tests. |
| `backend/retainiq/analysis/notebooks.py`, `notebooks/16_*` through `notebooks/22_*` | Phase 5 clean-kernel runner and seven reproducible lessons. |
| `docs/`, `powerbi/README.md`, `notebooks/README.md`, project README and planning documents | Measured portfolio report, phase guides, data contract and DAX foundations. |

### Commands and verification

| Check | Result |
| --- | --- |
| Apply Phase 5 local migration and run `python -m analytics.bi.run --model-version 4fd18808f1e672d0 --import-id …` | Passed after correcting the segment CSV charge field and handling all-null cumulative charges. Final run reused the database run ID, matched 18 rollups and completed in 28.06 s on shared Linux CPU. Clustering fit and comparison took 3.43 s. |
| `psql -v run_id=… -f analytics/sql/phase5/04_benchmark_business_intelligence.sql` | Returned scoped totals and 7,043 ranked customer rows. |
| `python -m pytest backend/tests ml/tests analytics/bi/tests` | 44 passed, including Phase 1–4, SQL isolation, cross-import constraints and latest-run selection. Existing Seaborn compatibility warnings remain. |
| `python -m retainiq.analysis.notebooks --phase 5` | Seven clean-kernel notebooks ran with rendered outputs. |
| Frontend format, lint, type and production build plus live service smoke check | Passed. |
| Artifact QA | Verified frozen Phase 4 and segmentation manifests, full projection and sample cardinality, ten CSV schemas and digests, report snapshot, figures, notebook outputs, and Markdown cross-references. |

### Limitations and handoff

Verification used Linux and local PostgreSQL. Windows commands are documented. Power BI Desktop and PBIX authoring remain future work. The dataset cannot establish dated churn, real receipts, CLV, or causal retention effects. All scores and plans here are benchmark decision-support examples. Phase 6 can integrate the typed scoped services with authentication and authorization, while operational decisions still require prospective validation, known units and legitimate outcome data.

## 2026-12-13 · Phase 6 FastAPI integration

Integrated tenant-scoped customer CRUD and Customer 360, raw CSV validation and imports, frozen single and batch predictions, persisted score history and SHAP, fitted segmentation and PCA, executive and revenue analytics, retention priorities and scenarios, safe model metadata and expiring reports. System liveness remains compatible with the Next.js diagnostics screen. Readiness reports individual dependency states. The public IBM Telco demo uses its own route set, viewer and pinned run.

| Changed area | Files |
| --- | --- |
| API and security | `backend/retainiq/main.py`, `core/config.py`, `core/runtime.py`, `api/errors.py`, `api/v1/routes.py`, `dependencies/auth.py`, `middleware/{limits,requests}.py`, `schemas/{health,platform}.py` |
| Domain and persistence | `repositories/store.py`, `services/{platform,ingestion,exports}.py`, `jobs/worker.py`, `supabase/migrations/20261213000300_api_platform.sql`, `supabase/migrations/20261213000400_api_read_performance.sql`, `supabase/local/api_roles.sql` |
| Runtime dependencies | `backend/pyproject.toml`, `backend/uv.lock`, `backend/.env.example` |
| Tests and collections | `backend/tests/test_platform.py`, `scripts/export_openapi.py`, `scripts/phase06_api.py`, `docs/retainiq-api.http` |
| Contract and application integration | `docs/openapi-v1.json`, `frontend/src/types/platform.generated.ts`, `frontend/src/lib/api/{client,platform}.ts` |
| Documentation | Eleven Phase 6 guides in `docs/` and `docs/learning/`, recorded example responses, plus `README.md`, `ARCHITECTURE.md` and `ROADMAP.md` |

### Verification commands and observations

- Applied both Phase 6 migrations to local PostgreSQL 16.2 and provisioned dedicated development logins. A live Uvicorn process on loopback port 8003 reported database, worker, model, segmentation and demo ready.
- Ran the local HTTP collection, the Next.js live health smoke check, and additional requests against model metadata, segmentation, map filters, analytics, concentration and retention routes. Verified 404 for a demo import mutation and an out-of-scope import, and 401 for a private request without authentication.
- Generated 125 OpenAPI paths and 128 method/path operations, including 49 public demo operations. Generated frontend types with openapi-typescript 7.10.1.
- Measured a warm 400-point response of 127,530 bytes and four concurrent customer-list clients. The profile and observed cold SHAP behavior are in [API performance](docs/API_PERFORMANCE.md). A two-row synthetic import measured 1,784.54 ms from submission to observed completion with 150 ms polling in local PostgreSQL.
- Ran `python -m pytest backend/tests ml/tests analytics/bi/tests tests --tb=short -q` with the local disposable-test admin, explicit benchmark import ID and the frozen ML version. Result was 50 passed with two existing Seaborn deprecation warnings. The suite verified persisted prediction response serialization, private segment filtering, cross-tenant RLS and expired-lease recovery.
- Ran `npm run typecheck`, `npm run lint`, `npm run format:check` and `npm run build` after regenerating the TypeScript contract. All passed. Swagger UI and ReDoc returned 200 and live OpenAPI matched the exported JSON exactly.
- Both frozen artifacts were loaded and prior baseline inference was reproduced. No retraining or edits to the Phase 4 frozen metrics were needed.

### Operating limits and handoff

Hosted Supabase sign-in, refresh and signing-key rotation still require verification against the selected project. Tests use real local PostgreSQL, signed ES256 tokens and a mocked JWKS network provider. Windows startup is documented. Commands were executed on Linux. The pending queue is transactional and uses tested expired-lease reclaim, with stage progress and bounded retries. A live process-kill recovery drill remains open. The public demo and financial scenarios have benchmark and counterfactual limits. The existing frontend still hosts the engineering diagnostics screen. The schema and client can support the next authorized frontend phase once the hosted Auth environment is configured.

## 2026-12-13 · Phase 7 public website

Implemented the public homepage, platform, intelligence, use cases, planned pricing, resources, benchmark demo and sign-in availability. Moved the existing health page to `/diagnostics` and updated its HTTP smoke test. The original RetainIQ identity uses an angular SVG symbol, a two-tone wordmark, local variable type, favicon and a generated Open Graph image.

| Area | Files |
| --- | --- |
| Public application | `frontend/src/app/(marketing)/`, `frontend/src/app/(development)/diagnostics/`, root metadata, icon, Open Graph image, robots and sitemap |
| Brand and graphics | `frontend/public/brand/`, `frontend/src/components/marketing/`, `frontend/scripts/write-continuum.mts` |
| Benchmark integration | `frontend/src/lib/preview.ts`, `frontend/src/lib/api/{platform,public-preview}.ts`, `frontend/src/app/api/public/` |
| Browser verification | `frontend/e2e/phase-07.spec.ts`, `frontend/playwright.config.ts`, `frontend/scripts/capture-phase-07.mjs`, `tests/check_running_services.py` |
| Dependencies and operating notes | Frontend manifest and lockfile, environment example, eleven Phase 7 guides, README, architecture, setup and roadmap |

Prototype and rendered review established the folded particle routing, poster fallback, 1,800-point software rendering tier, brighter path tracing and selectable desktop hero text. Fine-pointer hardware uses up to 6,100 points. Reduced motion, an unavailable WebGL context or context loss shows the SVG composition. Benchmarks are independently fetched from the existing public demo API, with input allowlists, scope guards, response validation, timeouts and retry states. Historical data, pricing claims and business metrics were not invented.

### Commands and initial verification

- Ran `npm run build`, `npm run typecheck`, `npm run lint` and `npm run format:check` against the production sources. All passed.
- Ran `python -m pytest backend/tests ml/tests analytics/bi/tests tests --tb=short -q` with the existing disposable test database and frozen artifacts. All 50 tests passed with the two existing Seaborn warnings.
- Started Next.js over port 3000 and used the working Phase 6 loopback API over port 8003. Verified diagnostics against live health and received successful normalized overview, SHAP, PCA, Customer 360, exposure and planning responses. Verified Open Graph PNG and robots routes.
- The local preview serves the home route. Hosted authentication, real billing, the full analytical map and private workspace dashboards remain future work. The known canonical origin is optional, and an integrated AMD Windows system remains outside the measured environment.
- Ran the seven general Chromium tests with the live demo enabled and the separate SwiftShader graphics test. All eight passed. Checks covered route navigation, eight viewport widths, menu touch and Escape, keyboard tabs, loading, retry and empty states, live model results, role-safe public profiles, projection selection, scenario inputs, reduced motion, WebGL recovery and touch scrolling while the canvas was active. The axe scan returned zero findings in the tested pages and rules.
- Captured desktop, mobile, hero, navigation, benchmark and pricing screens. Captures and runtime evidence are in `docs/assets/phase-07/`. After inspecting the renders, boosted the signal-path contrast and introduced software opt-in and demand rendering. The software capture measured 228,315 initial transferred JavaScript bytes and 469,998 after 3D. The software renderer was still slow in this lab, so platform-specific performance and field INP remain open.

### Final graphics and layout verification

- Added the derived WebP poster, retained the SVG format fallback, and verified the running site served the WebP. Preloaded local Manrope and Space Grotesk via `next/font/local` and kept consistent headline line breaks. Both preloaded WOFF2 files served 200. Live diagnostics passed after the final restart.
- Ran `node scripts/measure-static.mjs` against the final build. Desktop and mobile measured 3.67 s and 2.93 s LCP, with zero observed layout shift. The initial software WebGL study and final static samples are in [the performance report](docs/FRONTEND_PERFORMANCE.md). A physical GPU, field INP and hosted sign-in still require verification.
- Repeated the viewport-width sweep and axe checks after the final poster and font changes. Both passed. The final format check, lint, strict TypeScript check and production build passed. The owner-only Cloud preview uses port 3000.

## 2026-12-13 · Phase 8 enterprise application

Implemented the Phase 8A enterprise housing under `/dashboard` and `/workspace`, including guarded private roles, server-rendered analytics, customers, predictions, model evaluation, datasets, reporting and settings. Added the shared-snapshot dashboard endpoint and optional frozen evaluation curve fields. The 50 backend regressions passed. Chromium verified the 8A benchmark workflows and authenticated-route redirect. The observed API bundle took 2.37 seconds in one local sample. Hosted Supabase credentials remain unavailable.

Milestone 8B adds the fitted 2D/3D customer map, Customer 360 links, counterfactual scoring and retention budget planning. The direct scenario request moved one benchmark propensity from 55.01% to 5.37% after an illustrative contract change. This is model sensitivity. See `docs/PHASE_08_PROGRESS.md` for milestone verification and outstanding items.

### Phase 8 integration and educational notes

- Dashboard and customer workflows use `frontend/src/components/workspace/`, the App Router scope group, and `frontend/src/lib/workspace/`. The server owns authentication cookies, role checks, typed queries, action validation and report downloads. Recharts renders business comparisons. The PCA viewer loads Three.js and React Three Fiber on request and retains a keyboard-selectable SVG and table.
- The additive FastAPI overview assembles six panels from one scoped snapshot. Model metrics add bounded curves and existing validation information. Regenerated `docs/openapi-v1.json` and `frontend/src/types/platform.generated.ts`. The frozen model, segmentation and original metrics were retained.
- The Copilot consists of the scoped Next.js route and the `copilot-contract.ts`, `copilot-evidence.ts` and `copilot-provider.ts` modules. It only uses allowlisted analytics and safe output schemas. Browser history retains bounded, display-safe evidence. Private customer-specific content stays in memory.
- Added actual prediction CSV exports, optional batch SHAP displays, and a risk-band share heatmap across fitted segments. The export escapes spreadsheet formulas and includes score provenance. Added Playwright coverage for the export and a scoped one-snapshot regression assertion to the existing PostgreSQL integration test.
- `docs/learning/PHASE_08_ENTERPRISE_APPLICATION.md` documents algorithms, component responsibilities, tool trust boundaries, the PowerShell setup, reproducible checks, practical exercises and interview questions. The phase checkpoint and API reference document the remaining credential-dependent checks.

### Phase 8 commands and results

- Ran `npm run build`, `npm run typecheck`, `npm run lint` and `npm run format:check`. The Linux production build and checks passed. The build defaults Open Graph metadata to the localhost origin when `SITE_ORIGIN` is unset.
- Ran `python -m pytest backend/tests ml/tests analytics/bi/tests tests --tb=short -q`. All 50 passed with the two pre-existing Seaborn warnings. Ran `npm run test:copilot` with `RETAINIQ_COPILOT_EVIDENCE_URL` pointed at the local benchmark API. Six checks passed. Added credential-free provider contract tests to the existing frontend CI workflow.
- Ran `npx playwright test e2e/phase-08.spec.ts --workers=1` with the production app and live demo enabled. CSV scoring and export passed. The final capture used `frontend/scripts/capture-phase-08.mjs` with the Copilot option and saved the capture evidence and timings to `docs/assets/phase-08/`. The test suite hit a 15-second revenue navigation wait in one loaded run. The analytics page rendered during final capture.
- Ran `python tests/check_running_services.py --backend-url http://127.0.0.1:8057` against the local build. Frontend and backend diagnostics agreed.
- Repeated the dashboard route check with exact heading assertions and a wait aligned to the configured API timeout. The dashboard check and the Phase 7 homepage navigation smoke test passed. All seven Phase 8 browser workflows passed across the original and targeted runs.
- A disposable private browser check passed using locally signed test JWTs, the production frontend, real FastAPI handlers and PostgreSQL. It exercised customer creation, Customer 360, CSV validation, asynchronous import, the saved quality report, viewer permissions and cross-organization denial. The first harness attempt omitted the repository root from its import path and failed to load an analytics module. Adding the root resolved the harness error, and the Windows guide now sets the complete import path explicitly.
- Actual hosted Supabase sign-in, a live Groq completion, and physical integrated graphics remain unverified. The screenshot pass reported 11.91 seconds to the overview heading and 5.88 seconds to the map on this Cloud machine. Browser runs and credentials are recorded in `docs/PHASE_08_PROGRESS.md`.

### Groq verification on Codex Cloud

- A temporary credential-bearing frontend reached the Copilot provider path, which returned HTTP 502. Direct outbound HTTPS to Groq failed. With the environment proxy and `NODE_USE_ENV_PROXY=1`, Node 24 reached the Groq models endpoint and received the expected unauthenticated HTTP 401. Loopback is excluded from proxying.
- Documented the proxy startup option in the Phase 8 guide. The existing private process environment cannot be read to recover its credential. A fresh authenticated Copilot request is pending a secure restart.

### Phase 9 initial release verification

- Began the roadmap's release verification while waiting for the complete supplemental brief. Created `docs/PHASE_09_PROGRESS.md`.
- Added the optional `--require-ready` check to `tests/check_running_services.py`. Ran it against the existing Cloud frontend and API at ports 3000 and 8057. Frontend diagnostics matched FastAPI and the five component checks reported ready.
- Both Compose configurations validated. The initial Phase 9 baseline had 12 passing frozen-model and BI tests, and all ten governed Power BI CSV checksums matched their manifest. Power BI Desktop refresh, hosted integrations, recovery and rollback remain unverified.

## 2026-12-14 · Phase 9A SaaS infrastructure

Added Supabase email confirmation and recovery flows, account-scoped workspace selection and creation, settings and invite management, tenant retention and dataset preferences, browser history opt-out, and a Stripe test billing foundation. The six migrations and typed API preserve authoritative identity checks and keep test billing separate from the public benchmark. The temporary demo and hosted integrations remain distinct.

Executed `python -m pytest backend/tests ml/tests analytics/bi/tests tests -q --tb=short` against disposable PostgreSQL and frozen artifacts. **52 passed** with two existing Seaborn warnings. Next.js production build, ESLint and TypeScript passed. No hosted Supabase email or Stripe transaction was performed. See `docs/PHASE_09_PROGRESS.md` and `docs/learning/PHASE_09_SAAS_OPERATIONS.md`.

### Phase 9B Power BI and reporting

Added the reconciled Power BI authoring kit and extended the tenant-scoped report worker with four analytics views, modeled retention and frozen model performance. Added paginated branded PDF and retained CSV/JSON. Verified 10 export hashes, 10 SQL reconciliation measures and both segments with `python powerbi/reconcile.py`. Eight platform tests passed with generated PDFs and cross-tenant denial, TypeScript passed, and Poppler parsed the benchmark executive render. Power BI Desktop and PBIX generation are unverified.

### Phase 9C MLOps

Generated a reproducible 4,225-row aggregate training reference for model 4fd18808f1e672d0. Added RLS-scoped drift and prediction monitoring, process-local latency counters and a reviewed local activation registry. Eleven focused integration and monitoring tests passed. The registered baseline was verified and approved in a disposable activation record. There was no real runtime promotion, second-model rollback or retraining. The frontend build, TypeScript and lint passed.

### Phase 9D release preparation

Prepared Docker, CI and the recovery drill, checked local browser workflows and measured benchmark latency. The backend/ML/BI suite passed 55 tests and Chromium passed 17. Copilot passed six local checks. Both Compose files and Dockerfile build definitions validated. Audited the locked stack, upgraded PyJWT to 2.15.0, repeated verification, and recorded zero known findings from the final local Python and production npm queries. Restored a disposable PostgreSQL fixture and reconfirmed tenant visibility. No remote CI run, public deployment, or hosted integration is claimed. Results and commands are in the Phase 9 checkpoint and deployment guide.

### Phase 9E learning package and final acceptance

Wrote 34 numbered lectures with prerequisites, concepts, mathematical or engineering rules, worked examples, annotated real-source excerpts, workflow diagrams, debugging, exercises and solutions, interview answers, and revision notes. Added a consolidated handbook, mathematics guide, source walkthrough, 18 standalone architecture diagrams, and the twelve-week schedule in `docs/learning/`. Linked Phase 9 SaaS, BI, career and deployment materials and completed the specification audit, known limitations, release checklist and screenshot-directory instructions. Updated README, roadmap, changelog and security verification scope.

- A local content check validated lecture sequence, all required heading sections, 34 exact source excerpts and local documentation links. The course totals 18,909 words, including snippets. Mermaid 11.12.2 parsed and rendered 52 diagrams in Chromium, which includes 18 standalone diagrams and 34 lesson workflows.
- Ran `python powerbi/reconcile.py` and `python tests/check_running_services.py --backend-url http://127.0.0.1:8057 --require-ready`. Both passed.
- Added credential-free Playwright coverage to Linux CI. Ran `npm run test:e2e` against a second local Next.js production server with an unavailable backend, no Groq and installed Chromium. Nine tests passed and eight were intentionally skipped. Stopped the temporary server.
- Measured artifact bytes and opt-in homepage SwiftShader frame cadence and recorded real local results alongside published hosting-plan limits. No production screenshots were captured.
- Local work and classroom materials are ready for review. Hosted integrations, Desktop Power BI, real cross-version rollback, remote CI and full container runtime require the checks recorded in `docs/FINAL_ACCEPTANCE_REPORT.md`. Public release and the final educational ZIP await the separate owner brief.

### Final release verification

The owner authorized the final release to the existing GitHub, frontend and portfolio targets. The local PostgreSQL tests and 17 Playwright checks passed. Power BI reconciliation verified ten files. The release work reuses frozen churn and segmentation artifacts and records their manifest checksums in `docs/ML_DEPLOYMENT.md`. See `docs/FINAL_RELEASE_PROGRESS.md` for production gates and observed results.

### Workspace home navigation

The workspace wordmark opens the public homepage, and the desktop and mobile header now expose a dedicated Home icon. The sign-in screen has a labeled homepage link. The Reports screen explains the download requirement in demo mode. ESLint, TypeScript, and the production build passed. The targeted Playwright run passed desktop and mobile homepage navigation and the sign-in guard. It skipped the live benchmark monitoring test because this run had no benchmark backend.
