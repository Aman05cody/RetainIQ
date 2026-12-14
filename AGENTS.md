# RetainIQ project instructions

RetainIQ is a standalone B2B SaaS project for customer intelligence and retention. Its tagline is **Customer Intelligence, Reimagined.** This file applies to the entire RetainIQ repository.

## Scope and workflow

- Read [PROJECT_SPEC.md](PROJECT_SPEC.md), [ARCHITECTURE.md](ARCHITECTURE.md), [ROADMAP.md](ROADMAP.md), and [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) before changing the project.
- Work inside the RetainIQ project. Never modify any existing unrelated project. Preserve user changes and verify the current workspace before editing.
- Implement only the phase and scope the owner has requested. Wait for the owner before starting the next phase. Use the [roadmap](ROADMAP.md) to identify prerequisites still pending.
- Follow normal application entry points when verifying functionality. Keep changes modular, readable, maintainable, and scoped. Reuse existing code when it preserves behavior. Add dependencies for concrete needs and document significant departures from the architecture.
- Use `frontend/` for Next.js, `backend/` for FastAPI, and `ml/` for reusable pipelines. Use versioned product routes under `/api/v1/`.
- Preserve Windows PowerShell support and native startup without Docker. Use `npm ci` and `uv sync --locked` to install dependencies. Run the relevant [local checks](docs/SETUP_GUIDE.md) before handoff. Obtain explicit approval for deployment.

## Stack and engineering constraints

- Use Next.js App Router and TypeScript, Tailwind CSS and shadcn/ui, Motion and GSAP, Three.js and React Three Fiber, and Recharts and Plotly according to the responsibilities in [ARCHITECTURE.md](ARCHITECTURE.md).
- Use Python 3.11 and FastAPI, PostgreSQL and Supabase Auth, Pandas, NumPy, SciPy, scikit-learn, XGBoost, LightGBM, and SHAP. Use Groq for the copilot, MLflow for experiments, SQL and Power BI for analytics integration, Pytest and Playwright for testing, and Docker and GitHub Actions for repeatability.
- Keep secrets in environment variables or platform-managed environment injection. Commit variable names and safe documentation. Keep credentials, raw private data, and sensitive model artifacts out of source control and logs.
- Enforce tenant isolation in the API, database policies and constraints, storage, workers, caches, exports, AI tools, and integration paths. Verify identity and current membership server-side. Use least privilege and cover cross-tenant access in integration checks.
- Design jobs and webhooks for duplicate delivery, concurrency, and partial failure. Use observable, bounded work and transactional writes where appropriate. Keep CPU development and integrated graphics usable. Prefer affordable services and explain paid dependencies.
- Every implemented feature must work on its documented path. Give unavailable, loading, empty, stale, and error states honest copy. Clearly label approved demo data and all test-mode billing functionality.

## Data and machine learning integrity

- Never fabricate dataset values, model metrics, testimonials, or customer logos. Never display hardcoded analytics as real results. Document dataset provenance and authorization. Label test fixtures as test-only and keep them out of live analytics.
- Build features using information available at prediction time. Use chronological splits with matured labels and fit all trainable preprocessing within training folds. Keep calibration, threshold selection, and final evaluation separated. Verify leakage controls before reporting results.
- Version datasets, contracts, training runs, features, models, scores, and explanations. Publish measured metrics with cohort, timeframe, coverage, and units. State metric assumptions and show unsupported or unavailable output explicitly.
- Preserve immutable raw inputs and verified provenance. Keep source dates, processing dates, observed labels, and predictions distinct in storage and reports. Use the scoped roles and reproducible checks described in [the data engineering guide](docs/ETL_PIPELINE.md).
- Treat SHAP values as model contributions and what-if results as sensitivity analysis. Keep simulator outputs and observed outcomes distinguishable. Keep provider prompts tenant-scoped and use only authorized, bounded analytical tools.

## Design and accessibility

- Maintain an original premium design with cinematic type, editorial layouts, purposeful motion, subtle lighting, and interactive data graphics. Favor clear hierarchy and restraint in gradients, cards, glow, and glass effects. Use approved imagery and evidence-based public claims.
- Support keyboard navigation, visible focus, meaningful text and labels, adequate contrast, and reduced motion. Provide table or static alternatives for interactive chart and map views. Check responsive behavior and resource use.

## Educational documentation and verification

- Document every important architectural decision, algorithm, mathematical concept, API, SQL query, and frontend implementation as it ships. Write for a computer science student who wants to reproduce and understand the system.
- For architecture, record the problem, alternatives, decision, tradeoffs, and operational consequences. For ML and analytics, define the inputs and formulas, explain the method and assumptions, and include reproducible checks. For APIs and SQL, document contracts, auth, errors, grain, joins, and how outputs are consumed. For frontend work, discuss rendering boundaries, state, semantics, motion, accessibility, and performance. Use diagrams and verified examples where they improve understanding.
- Verify each deliverable against the spec and phase exit criteria. Run relevant checks, including stable regression coverage for security, data integrity, and model correctness. Differentiate checks that passed, failed, or could not run. Keep measured output separate from expectations.
- Update [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) with a dated entry listing completed work, changed files, commands run, test results, known limitations, and remaining tasks. Document scope decisions and why they were made.
