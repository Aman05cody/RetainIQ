# RetainIQ final release progress

## Repository audit and release candidate

- Audited the Phase 0–9 evidence and checked the existing source, ignored paths, locked dependencies, public routes, local PostgreSQL, pinned models and governed benchmark.
- Confirmed access to `Aman05cody/RetainIQ` with the authorized GitHub identity. The public target has no remote HEAD and the local checkout had no commit or remote.
- The local FastAPI readiness probe reports the database, churn model, segmentation model, worker and benchmark as ready. The frontend diagnostics agree. The ten Power BI exports reconcile to 7,043 customers, 1,869 observed churn records and two segments.
- Hosting preflight found no RetainIQ project in the connected Vercel account. A production backend URL, a hosted database connection and trusted production model storage have yet to be verified. Local or temporary Cloud URLs cannot satisfy the production release check.
- The repository publishes its existing source and attribution notes under default copyright until the owner selects a redistribution license. Frozen benchmark data, large archives, runtime dependencies and private artifacts remain excluded from the source commit.

## Release gates

| Step | Status |
| --- | --- |
| 1–2 · Audit and fixes | Audit started. Retain the established landing page and existing trained models. |
| 3 · Tests and builds | Final local regressions and production build in progress. |
| 4–5 · GitHub release and push | Target and account verified. Initial commit and push pending final checks. |
| 6–9 · Hosting, production verification, screenshots and README | Requires a verified deployment with a ready backend. |
| 10–12 · Existing portfolio | Gated on successful production verification. |
| 13–14 · Learning kit and handover | The course and handbook exist. Package using the final verified release status. |

Next execution step: finish the regression results, record any fixes and verify the reviewed snapshot before its first push.

### Regression and distribution evidence

- Python passed 54 checks with one SQL comparison skipped on the first invocation because an import identifier was absent. Reran the single SQL comparison with the verified local import and it passed. PostgreSQL tests used disposable databases.
- All 17 Playwright tests passed against the local benchmark. Coverage included touch and desktop navigation, reduced motion, software WebGL and fallback, PCA, predictions, retention, scoped customer views and monitoring.
- All six Copilot checks passed with actual local benchmark evidence and mocked or fail-safe provider behavior. npm production dependency audit found zero vulnerabilities.
- Added archive ignore rules and authoritative SHA-256 fingerprints for transferring the two frozen versions to trusted storage without retraining.
