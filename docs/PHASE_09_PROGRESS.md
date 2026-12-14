# Phase 9 release verification

Started with the repository roadmap on 2026-12-13. The roadmap authorizes release verification and identifies operations, recovery, accessibility, performance, and model rollback as workstreams. The full brief was received after the initial readiness checkpoint. Milestones proceed in the requested order on the existing workspace.

## Local release gate

From the repository root with both services running, use the existing smoke test. The optional readiness gate distinguishes a working HTTP connection from a stack that can serve the configured benchmark.

```powershell
uv run --project backend --locked python tests/check_running_services.py --frontend-url http://127.0.0.1:3000 --backend-url http://127.0.0.1:8002 --require-ready
```

FastAPI's readiness endpoint evaluates the database, configured model and segmentation artifacts, worker, and benchmark. The frontend diagnostics page independently retrieves FastAPI's health summary. The test requires the displayed summary to match the API and, with the flag, requires HTTP 200 and readiness status `ready`. An HTTP failure or a non-ready status exits unsuccessfully. Hosts using another backend port must pass that origin.

## Evidence and outstanding checks

| Area | Result |
| --- | --- |
| Running Cloud app | Frontend diagnostics matched FastAPI. The new readiness gate passed at ports 3000 and 8057. All five FastAPI components reported ready. |
| Compose setup | Both existing files passed configuration validation. The database file used a placeholder for interpolation. Container runtime readiness remains a separate check. |
| ML and BI baseline | The initial Phase 9 baseline passed 12 frozen-model and business-intelligence tests. All ten Power BI CSV checksums matched their manifest. |
| Hosted services | Live Groq and hosted Supabase verification remain pending. The local test does not require these services. |
| Release exit criteria | Representative performance, accessibility review, backup and restore drill, model rollback, Power BI Desktop refresh, and operating targets remain open. |

The final release, public deployment, portfolio update and education ZIP are reserved for the separate Final Master Prompt.

## 9A · SaaS infrastructure checkpoint

**Implemented and locally verified:** verified identity before organization selection, private workspace creation and dataset onboarding, membership discovery and switching, personal profile, owner/admin team controls, email-bound single-use invitations, retention defaults, dataset quality preference, and the Copilot tab-history privacy option. Stripe test mode can create checkout and portal sessions for owners, synchronize signed subscription events, and enforce the optional private per-batch entitlement limit.

**Actual checks:** the backend, ML and analytics suite passed **52 tests** with two pre-existing Seaborn warnings. New PostgreSQL integration coverage verified expired JWT rejection, unauthorized workspace isolation, invitation redemption, role changes, retention defaults, pinned dataset isolation and privacy. Stripe used a mocked upstream checkout response and actual signed webhook fixtures persisted to PostgreSQL, including duplicate, stale, and live-mode rejection paths. Frontend lint, TypeScript and the production build passed.

**Configuration and limitations:** hosted email delivery, signup confirmation, recovery and real Stripe checkout/portal are unverified. Sessions expire and require sign-in again. The test billing deployment uses one configured recurring test price. Invitations provide a link for an operator to share. See [the SaaS operating guide](learning/PHASE_09_SAAS_OPERATIONS.md) for required server settings, email templates and billing scopes. Keep migrations 00500–01000 together with the updated backend.

**Files:** account and billing routers, Stripe adapter, workspace auth and settings, migrations 00500–01000, local auth bootstrap, generated API contracts, backend integration suite, and the SaaS operating guide.

**Next step:** implement 9B using the existing versioned Power BI benchmark export and tenant-scoped report jobs. Power BI Desktop authoring and hosted refresh remain external verification items.

## 9B · Power BI and reporting checkpoint

**Implemented:** a Power Query star schema, a 15-metric DAX library with a known-outcome denominator helper, the RetainIQ theme, six report page specifications, and a versioned holdout metrics companion CSV. Exports retain the existing governed benchmark classification. Private report jobs now support executive, customer, predictions, observed churn, segmentation, exposure, retention and frozen model results. Jobs deliver CSV for spreadsheets, JSON or branded paginated PDF. PDFs include scope, provenance and assumptions, with charts for supported group comparisons.

**Actual checks:** `python powerbi/reconcile.py` verified 10 checksums, 10 executive aggregates, two segment totals, and the exported scenario ROI values. It reproduced 7,043 customers, 1,869 observed churned, 456,116.60 source-unit charges and 141,203.0312 source-unit exposure. All eight platform integration tests passed, including actual PostgreSQL report job completion, PDF headers and trailer, CSV metadata, and cross-organization download denial. Poppler read a generated two-page executive sample and extracted the verified count. Frontend TypeScript passed.

**Configuration and limitations:** the Linux Cloud machine cannot author Power BI Desktop files. The kit contains no fabricated PBIX. Import and apply the model instructions in `powerbi/README.md` on Windows to verify DAX and refresh. CSV is the supported spreadsheet format. PDF rendering uses the existing Matplotlib analysis dependencies. No report is shared beyond its authorized workspace.

**Files:** `powerbi/RetainIQ.pq`, `measures.dax`, `RetainIQ.theme.json`, `model_evaluation.csv`, `reconcile.py`, and the Power BI guide. Reporting changes are in the platform schema, report services, API and download routes, UI, integration tests and migration 01100.

**Next step:** implement 9C with a versioned drift reference, scoped live observations and a reviewed lifecycle workflow.

## 9C · MLOps checkpoint

**Implemented:** a versioned training reference with fixed quantile buckets, PSI and Jensen–Shannon divergence, missingness and unseen-category rates, explicit review thresholds and sample minimums. The current model dashboard shows scope, artifact availability, risk bands, capped saved-score history and process-local per-tenant request counts, validation failures and latency. The reviewed lifecycle CLI verifies bundle checksums, input contract, dataset/split identity and comparative validation guards. The existing training CLI remains the reproducible candidate path.

**Actual checks:** 11 focused integration and monitoring tests passed. The known training reference regenerated from 4,225 actual rows and matched the committed aggregate byte for byte. Inspected the existing model, registered it and recorded an initial promotion in a disposable local activation file. Rollback and stale-review checks used explicit fixtures. The frontend production build, TypeScript check and ESLint passed. Frozen held-out ROC AUC is 0.85220, AP 0.66191, Brier 0.13394 and 10-bin calibration error 0.01920.

**Limitations:** production predictive performance requires matured prospective labels. Demo overlap with the reference is disclosed. Process counters reset and have a bounded organization cache. A genuine cross-version rollback needs a second approved bundle, which is not present. No new model training or runtime promotion was performed.

**Files:** `ml/drift.py`, `ml/references/`, `ml/lifecycle.py`, `ml/tests/test_monitoring.py`, the monitoring service and API route, runtime and repository instrumentation, dashboard, migration 01200, and [the MLOps guide](learning/PHASE_09_MLOPS.md).

**Next step:** 9D. Verify deployment configuration, performance, user flows, recovery procedures and final safeguards against the completed local stack.

## 9D · Release preparation checkpoint

**Implemented:** root-context CPU Docker image, read-only artifact mount, frontend standalone public assets, readiness gating, CI security/build checks, operating and recovery runbooks, release documentation, and four role-specific interview guides. Narrowed admin telemetry to the active tenant. Updated PyJWT from 2.10.1 to 2.15.0 without retraining.

**Actual checks:** final backend/ML/BI suite **55 passed** with two existing warnings. Chromium **17 passed**, including automated homepage/demo accessibility, desktop and mobile navigation, WebGL software fallback, benchmark workflows, workspace-picker auth guard and monitoring. Copilot evaluation **6 passed**, with real backend evidence and mocked provider handling. Final production build, TypeScript, formatting, ESLint, Ruff syntax checks, both Compose validations and both Dockerfile BuildKit checks passed. The final Python dependency scan covered 105 packages and reported no known vulnerabilities after the PyJWT upgrade. npm production audit reported zero. Candidate secret scan found no matching credential patterns across 336 candidate text files at scan time. The local repository had zero commits to scan. The isolated PostgreSQL drill restored a 171,459-byte fixture dump and verified the owner read and outsider denial.

**Measured environment:** see [local performance evidence](assets/phase-09/local-performance.json). API median single prediction 46.18 ms, eight predicted rows 58.34 ms, overview 249.52 ms and PCA map 415.58 ms. Chromium static homepage LCP 1,144 ms desktop and 668 ms mobile, with zero observed CLS in those two runs. These are local smoke samples. Hardware integrated graphics, field INP, hosted plans/cold starts and production load remain unmeasured.

**Unverified:** full Docker image execution and remote CI, real provider-backed Supabase/Stripe/Groq, Power BI Desktop refresh, production recovery targets and release infrastructure. Container recipe checks inspect build definitions and base metadata. The final release remains separate. The existing local service was restarted with the patched JWT dependency and passed readiness.

**Files:** Dockerfiles, Compose, CI, dependency lock, recovery drill, admin metrics, Playwright coverage, performance record, deployment/runbook, README, security and licensing notes, and `docs/career/`.

**Next step:** 9E. Build the 34 substantive lectures, handbook, model and mathematics walkthroughs, 18 verified diagram descriptions, 12-week plan, and final acceptance record.

## 9E · Learning, release audit and handoff checkpoint

**Completed:** all 34 authored lectures, the indexed handbook, 18 standalone architecture diagrams, the mathematics guide, the file-by-file source walkthrough and the twelve-week learning plan. The lectures include 34 exact source excerpts, unique illustrative worked examples and guided exercises, interview answers and short reviews. The earlier Phase 9 career materials, verified BI tutorial and engineering guides are linked from the course. Completed acceptance audit, known-limitations register, roadmap, release checklist and planned capture-path instructions.

**Actual checks:** the 34 lecture documents total 18,909 words including code, with 457–729 words per lecture. Verified 34 sequential identifiers, all required lesson sections, 34 exact source excerpts against the checkout, and the local documentation links. Mermaid 11.12.2 parsed and rendered all 18 standalone diagrams and 34 lesson workflow diagrams to SVG in Chromium without a failure. Re-ran Power BI reconciliation and the live readiness gate successfully. The isolated, credential-free Linux Chromium CI subset passed nine tests and skipped eight live-backend or SwiftShader-specific cases as intended.

**Additional Phase 9D evidence recorded at closeout:** production asset directory sizes and two versioned artifact sizes are in the performance measurement file. One opt-in SwiftShader run measured 60 browser animation-frame intervals at 50.0 ms median and 83.4 ms p95. This measures software presentation cadence. Reviewed documented resource limits for Vercel, Render and Supabase and recorded sizing and worker-lifetime constraints in the deployment guide.

**Files:** `docs/learning/course/`, `docs/learning/{RETAINIQ_HANDBOOK,MATHEMATICS,SOURCE_WALKTHROUGH,ARCHITECTURE_DIAGRAMS,TWELVE_WEEK_PLAN}.md`, `docs/{FINAL_ACCEPTANCE_REPORT,KNOWN_LIMITATIONS,RELEASE_CHECKLIST,DEPLOYMENT}.md`, `docs/assets/{phase-09,release}/`, `.github/workflows/ci.yml`, `README.md`, `ROADMAP.md`, `SECURITY.md`, `CHANGELOG.md` and `DEVELOPMENT_LOG.md`.

**Remaining verification and configuration:** hosted Supabase, Stripe test checkout and Groq, Power BI Desktop, full container runtime, remote CI, actual hardware, two-version model rollback and real operating targets. The release checklist also records publisher decisions for licensing, private artifact staging, screenshots and learner package preparation.

**Next step:** wait for the separate Final Master Prompt. Then use `docs/RELEASE_CHECKLIST.md` for staging verification, approved publication and final learner packaging.
