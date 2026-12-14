# RetainIQ implementation roadmap

Local implementation and release preparation through Phase 9 · 2026-12-14

The roadmap establishes sequence and exit criteria. Begin each implementation phase when the owner requests it. The [specification](PROJECT_SPEC.md) defines F01–F18. Each phase should deliver useful, verifiable behavior and an updated [development log](DEVELOPMENT_LOG.md).

| Phase | Scope and deliverables | Exit criteria |
| --- | --- | --- |
| **0 · Specification and architecture** | Product scope, technical architecture, roadmap, permanent repository instructions, and development log. | All 18 capabilities map to acceptance criteria and delivery phases. Documents resolve local references. |
| **1 · Engineering foundation** | Initialize the standalone monorepo, design tokens, development diagnostics, FastAPI system routes, locked dependencies, Docker, CI, and educational guides. | Both servers start and the diagnostics screen displays the live health payload. Backend tests, frontend formatting, lint, type checks, and production build pass. |
| **Foundation follow-on · Site and workspaces** | Deliver the public site, migrations, Supabase authentication, organization switching, team permissions, invites, and audit. F01, F02, F16. Membership enforcement and database policies are prerequisites for tenant-data work. | Sign-in and invite flows work. Two-tenant read/write isolation tests pass. Public and private paths meet keyboard and reduced-motion checks. |
| **2 · Data engineering, dataset and SQL** | Pin and profile a benchmark, build CSV validation and transactional ETL, add PostgreSQL and Supabase-compatible migrations with RLS, and prepare scoped SQL and BI exports. Foundation for F03, F04 and F12. | Benchmark provenance, dimensions and quality are measured. Retried imports are idempotent, tenant isolation is tested, and analytical outputs reconcile to the verified source. |
| **Data product follow-on · Customer 360 and ingestion UI** | Add authorized private storage, background upload jobs, actionable row errors, Customer 360, dashboard KPIs and freshness. F03, F04 and ingestion for F12. | Tenant workspaces are enabled. An approved input can move from upload to profile and dashboard, and SQL totals reconcile with the filters and visible coverage. |
| **3 · Exploratory and statistical analysis** | Execute reproducible benchmark notebooks, tests, reports, split preparation and statistical and financial analysis. | Figures and reports reconcile to the benchmark. Training-only diagnostics are isolated from full-data business reporting. |
| **4 · Churn and explainability** | Build point-in-time datasets, train and calibrate candidate models, log runs in MLflow, approve versioned inference, add batch scoring and individual SHAP explanations. F05, F06, batch scoring for F12. | Leakage checks and training reproducibility pass. Measured holdout results and model card meet agreed promotion criteria. Batch scores trace back to model and dataset versions. Verified explanations carry their correct output scale. If evidence is insufficient, retain the unavailable state and document the remaining data need. |
| **5 · Offline business intelligence, segmentation and retention** | Build benchmark exposure, value, segmentation, PCA, Customer 360, queue recommendations, planning, what-if and BI export contracts. Foundation for F03, F04 and F07–F12. | Validated scoped SQL agrees with offline reports. Segmentation and projection are repeatable. Benchmark exposure and scenario assumptions are explicit. |
| **6 · FastAPI integration** | Serve the benchmark and private workflows through versioned APIs, Supabase JWT verification, PostgreSQL RLS, durable jobs, reporting and typed Next.js contracts. | Local PostgreSQL integration, frozen inference, demo execution, contract generation, security tests and measured HTTP latency are verified. Hosted Auth remains an external verification step. |
| **7 · Public website and benchmark preview** | Deliver original branding, responsive public routes, the procedural WebGL hero, accessible analytical previews and pricing foundations. F01. | The public site, live benchmark, static hero fallback, browser tests, screenshots and measurements are verified. |
| **8 · Enterprise dashboard** | Build the authenticated workspace experience and portfolio analytics in the next authorized phase. | App flows and their hosted authentication assumptions are verified separately. |
| **9A · SaaS infrastructure** | Hosted-auth integration, account/workspace controls, PostgreSQL roles, invitations, settings and Stripe test billing. | Local authorization and webhook fixtures pass. Hosted email and test billing are explicit external checks. |
| **9B · Power BI and reporting** | Governed BI exports, Power Query, DAX, six page layouts, and scoped PDF/CSV/JSON reports. | Verified export reconciliation and private report tests. Desktop authoring and refresh require compatible tools. |
| **9C · MLOps** | Reference drift, scoped telemetry, retraining documentation, versioned artifact verification and reviewed promotion. | Frozen artifact, exact reference rebuild, integration tests and disposable activation succeed. A second approved version is needed to verify a real rollback. |
| **9D · Release preparation** | Security and dependency review, browser and integration tests, CPU deployment, recovery drill and operating documentation. | Local evidence and explicitly outstanding hosting, hardware and provider checks are recorded. |
| **9E · Education and acceptance** | 34 lectures, handbook, mathematics, walkthrough, 18 diagrams, twelve-week plan and career materials. | Course links and diagrams verify against the repository. Acceptance lists measured results and open criteria. |

## Decisions to resolve as evidence becomes available

| Decide by | Decision and evidence |
| --- | --- |
| Foundation and follow-on | Local toolchain and initial UI checks. Agree on the permissions matrix and workspace acceptance tests before tenant-data work. |
| Phase 2 | Approved dataset and provenance, field mapping, churn event semantics, historical depth, optional episode rules, currency normalization, and minimum import contract. |
| Phase 4 | Cohort scope, scoring horizon, calibration scheme, model promotion thresholds, and realistic outreach capacity, based on approved input and operating goals. |
| Frontend follow-on | Chart and rendering budgets, supported WebGL environments, and default point sampling, based on representative devices. |
| Phases 7–8 | Power BI refresh and licensing constraints, Groq data handling and quotas, drift windows, and test billing entitlement policy. |
| Phase 9 | Production hosting and residency, load and availability objectives, recovery targets, backup procedures, and data retention policy. |

## Phase handoff

Record the agreed scope, an end-to-end walkthrough, measured verification, known limitations, and unresolved decisions. Update domain diagrams, API/SQL notes, model cards, and learner-facing examples alongside the code they explain. Start follow-on work when the owner requests it.

The [Phase 9 checkpoint](docs/PHASE_09_PROGRESS.md) and [final acceptance report](docs/FINAL_ACCEPTANCE_REPORT.md) carry the verified local results. Public release activities require the separate owner brief.
