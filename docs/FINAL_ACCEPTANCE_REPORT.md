# RetainIQ final acceptance report

Assessment date 2026-12-14. The Cloud repository was tested against an actual local PostgreSQL database and the frozen IBM Telco benchmark. The table separates evidence for the delivered product from external, dataset and workflow prerequisites.

## Phase acceptance

| Phase | Status | Evidence and open criteria |
| --- | --- | --- |
| 0 · Specification | Implemented and verified | Specifications, architecture, roadmap, and permanent project guidance cover F01–F18. |
| 1 · Engineering | Implemented and verified | Standalone frontend and API, dependency locks, diagnostics, initial tests, native startup instructions and build definitions. Local readiness verified. |
| 2 · Data | Implemented and verified | Pinned dataset, typed ETL, PostgreSQL load, scoped analytics, a measured data quality report and governed exports. |
| 3 · Data science | Implemented and verified | Reproducible benchmark partitions, statistics, exploratory reporting, and measured Pandas/SQL reconciliation. Temporal historical analysis is unsupported by available data. |
| 4 · ML | Implemented and verified | Frozen version, disjoint fit/calibration/validation/test, preprocessing fitted in train folds, benchmark held-out evaluation and SHAP. Production point-in-time validation is unsupported by available data. |
| 5 · Business intelligence | Implemented and verified | Benchmark KPI, clustering and PCA, exposure, prioritization and what-if. Real revenue forecasts and treatment effectiveness are unsupported by available data. |
| 6 · API | Implemented and verified | Versioned contracts, scoped real PostgreSQL integration, durable reports and imports, JWT/JWKS fixtures and CPU measurements. Hosted signing and delivery remain external. |
| 7 · Website | Implemented and verified | Established homepage, rendered navigation, public routes, mobile, touch, WebGL and static fallback, reduced motion and targeted axe. Physical integrated graphics remains unverified. |
| 8 · Dashboard | Partially implemented | Public and scoped private workflows, map, insights, model explanations, simulator, planning and local Copilot evidence verified. Live Groq is blocked by external configuration and prior provider connectivity. |
| 9A · SaaS | Partially implemented | Hosted authentication and Stripe provider round trips are blocked by external configuration. Local identity, workspace roles, invitations, privacy, defaults, entitlement and webhook state verified through PostgreSQL and provider fixtures. |
| 9B · BI and reporting | Partially implemented | BI files reconcile and local PDF/CSV/JSON exports work. DAX execution, PBIX authoring and Power BI Desktop refresh are blocked by the unavailable compatible environment. |
| 9C · MLOps | Partially implemented | Verified artifact inspection, isolated initial activation, training reference, scoped drift and monitoring. Comparison and rollback guards use fixtures. Real second-version rollback and hosted model operations remain unverified. |
| 9D · Release preparation | Partially implemented | Local build and tests, scoped recovery, checks of container definitions and CI configuration. Full Docker image runtime, remote CI, hosted integrations and representative hardware checks remain unverified. |
| 9E · Education | Implemented and verified | 34 lectures, 18 standalone architecture diagrams, handbook, mathematical guide, source walkthrough, 12-week plan, and four career guides. Final learner ZIP is reserved for the separate release. |

## Product specification audit

| ID | Status | Acceptance evidence and limits |
| --- | --- | --- |
| F01 · Public site | Implemented and verified | Homepage headline and interactive hero preserved. Public navigation and showcase, mobile, reduced motion and fallback exercised. |
| F02 · Auth and workspaces | Blocked by external configuration | Supabase signup, verification, login, logout, recovery, callbacks and expiry handling implemented. Workspace creation, role and switch checks run with signed local identity. Real hosted mail and auth require configured Supabase. |
| F03 · BI dashboard | Implemented and verified | Shared scoped snapshot, filters, governed counts, defined units, and actionable views. Genuine historical windows are unavailable. |
| F04 · Customer management | Partially implemented | Directory, manual feature management, Customer 360, scores and links verified. Longitudinal subscription events and complete action history are unavailable. |
| F05 · Churn scoring | Implemented and verified | Frozen CPU artifact, feature validation, real scores and version lineage. Validated only for benchmark snapshot propensity. |
| F06 · Individual SHAP | Implemented and verified | Group-level additivity, raw scale, baseline and aligned input. Actual benchmark response measured. |
| F07 · Segments | Implemented and verified | Two governed frozen segment assignments with reference comparison, sizes and drill-down. |
| F08 · 3D PCA map | Implemented and verified | Real PCA data, selection paths and 2D and structured alternatives. Chromium software WebGL exercises and mobile checks executed. |
| F09 · Revenue exposure | Unsupported by available data | Source-charge total, flagged charge and propensity proxy verified. Verified currency, cash receipts and future time horizon are absent for realized revenue or forecasts. |
| F10 · Retention priorities | Partially implemented | Ranked recommendations and equal-cost scenario budget optimization work. Assigned intervention execution, outcomes and follow-up history are not implemented in the workspace. |
| F11 · What-if | Implemented and verified | Scoped API and browser checks compare original and alternative valid input predictions under the same model. |
| F12 · CSV and batch | Implemented and verified | Private import jobs, validation, prediction persistence and public benchmark CSV scoring tested. |
| F13 · Copilot | Blocked by external configuration | Scoped local analytic evidence and provider response contracts verified. A live authenticated Groq round trip remains open. |
| F14 · Monitoring | Partially implemented | Feature drift, prediction distributions, capped tenant window, sample warnings, active artifact state and process telemetry implemented. Prospective score performance is unsupported without matured labels. |
| F15 · Reports | Implemented and verified | Private report generation and download tested, including real paginated PDFs, CSV, JSON and tenant denial. |
| F16 · Team and role | Implemented and verified | Role actions, scoped invites and owner safety exercised locally. Hosted delivery and organization-wide audit review/export require follow-up. |
| F17 · Stripe test mode | Blocked by external configuration | Test sessions and signed event handling implemented. SQL fixture deduplication, role, entitlement and event freshness tests pass. Live test-provider checkout/portal remain open. |
| F18 · Power BI | Partially implemented | Governed benchmark schema, typed Power Query, DAX, six-page setup, theme and reconciliation provided. Hosted/tenant refresh and evaluated Power BI artifact await configuration and Windows authoring. |

## Phase 9 verification evidence

| Area | Observed result |
| --- | --- |
| Database and API | 55 total Python tests passed across backend, ML, BI and repository checks, with two existing Seaborn warnings. Signed local tokens and actual disposable PostgreSQL were used. |
| Browser | 17 Playwright tests passed against the live local benchmark, including targeted axe checks, mobile/touch and SwiftShader. |
| CI browser subset | A separate production-build run with no backend or Groq passed 9 tests and skipped the 8 live or software-WebGL checks as intended. Added this subset to Linux CI. Remote CI remains unverified. |
| Copilot | Six checks passed. Upstream ordering and provider errors used mocks; evidence came from the local API. |
| Build and configuration | Production Next.js build, TypeScript, ESLint, formatting, Ruff syntax and undefined names, dual Compose validation and both Dockerfile checks passed. |
| Recovery | A disposable PostgreSQL fixture produced a 171,459-byte dump. Restore confirmed an authorized owner read and outsider denial. |
| Security | Updated PyJWT 2.10.1 to 2.15.0 after 17 local audit findings. The subsequent audit of 105 Python packages and the production npm audit each returned zero known findings. Tenant-specific operational counters replaced a global read. Candidate credential scan found no patterns across 336 source files at the time of scan. Git had zero commits. |
| Local performance | Median single prediction 46.18 ms, eight-row batch 58.34 ms, SHAP 132.34 ms, overview 249.52 ms, and 400-point map payload 415.58 ms. Static home LCP 1,144 ms desktop and 668 ms mobile from one local sample each. Both measured zero CLS. An opt-in SwiftShader sample recorded 60 intervals at 50.0 ms median and 83.4 ms p95. |
| Frozen ML | Held-out n=1,409, model `4fd18808f1e672d0`: ROC AUC 0.85220, AP 0.66191, Brier 0.13394, ECE10 0.01920, F1 0.6343. These results retain the original model and evaluation. |
| Readiness | The strict local gate confirmed database, model, segmentation, worker and benchmark health. |

See [checkpoint detail](PHASE_09_PROGRESS.md), [local measurement file](assets/phase-09/local-performance.json), [model evaluation](MODEL_EVALUATION.md), and [known limitations](KNOWN_LIMITATIONS.md).

## Separate final release

The local portfolio demo and educational source are ready for review. Select hosting, license and permitted release artifacts before publisher handoff. The host must verify actual production configuration, service integrations and operating targets. Use the [deployment runbook](DEPLOYMENT.md), [security scope](../SECURITY.md), and [contribution workflow](../CONTRIBUTING.md).
