# RetainIQ known limitations

## Dataset and analytics

The IBM Telco source is a snapshot with a publisher label. It has no verified observation and churn dates, validated future horizon, source currency, payments or intervention history. The share of positives, charge totals and exposure proxy retain those semantics in app, exports, reports and teaching material. Private schemas can hold approved imports; benchmark-only models require independent prospective validation before operational use. Use recorded monthly amounts as source units. Cohort attribution, monthly trajectory or realized retention lift requires new evidence.

The existing logistic model has frozen benchmark calibration and threshold policy. Some snapshot features could fail a point-in-time production availability test. Group calibration and false-positive metrics differ. Review fairness, outcome maturity, new data characteristics, and threshold policy with the owner before production use. SHAP explains raw model output and scenarios are sensitivity or assumption-based budgeting calculations.

## Workspace and external services

| Area | Current limit / required verification |
| --- | --- |
| Supabase | Run hosted signup, email confirmation, recovery, session expiration and JWKS rotation using the selected project and redirect allowlists. Managed access token expiry requires re-authentication. |
| Invitations and data settings | Invites are single-use, email-bound links shared by an authorized operator. Dataset selection pins a quality report. Organization-wide audit review/export, full retention-policy controls and a complete tenant delete workflow are outside current settings. |
| Customer history | Customer 360 and current snapshot profiles are available. Longitudinal subscription records, assignment of retention interventions and treatment outcomes are not available in those workflows. |
| Stripe | Test mode only. One recurring price and an optional unsubscribed batch bound. Reconcile actual hosted checkout, billing portal and signed test events before relying on billing state. No payment collection has been enabled. |
| Groq | The bounded evidence provider passed mocked contract tests. Live authenticated requests need secure provider configuration and network access. A prior egress check reached the unauthenticated endpoint using Node 24 proxy mode. |
| Power BI | The public benchmark kit is reproducible. Use Power BI Desktop on a compatible Windows system to load the Power Query model, verify DAX, author a PBIX and test refresh. Tenant-specific Power BI Service distribution and refresh need a reviewed access strategy. |
| Reports | Private report jobs return CSV, JSON and PDF. Spreadsheet use is via CSV. Native XLSX and direct report sharing outside the workspace are absent. Report lifetime defaults to 24 hours. |
| Monitoring | Known-sample minimum is 100. Features and saved active-model predictions are capped. Process-local counters reset on restart and are not a fleet time series. Benchmark reference overlaps the demo. Mature prospective outcomes are required to calculate live model performance. |
| Model operations | Explicit promotion uses a verified local candidate, review guardrails and an activation decision. A genuine rollback requires a second approved bundle. Hosted MLflow, scheduling and durable fleet-wide monitoring are not configured. |

## Deployment and verification

Container definitions were checked with BuildKit and Compose. Full image builds and runtime health require a machine with sufficient storage. GitHub Actions is prepared and has no observed remote execution. The Vercel, CPU provider and Supabase deployment settings are unprovisioned. Verify current limits for persistent storage, cold starts, process memory, request deadlines and worker lifetime before selecting a plan. No commercial availability, privacy compliance or recovery target has been certified.

The local restore validated a fixture, separate from real backups or provider-managed Auth storage. Set approved encrypted backup retention, RTO/RPO and restricted credentials before any production import. Dependency advisories can change. The Phase 9 dependency and text scans ran against the then-current versions and files; the Git history was empty.

Browser timing is a local Chromium static sample. One forced SwiftShader WebGL run describes software frame cadence. Physical integrated AMD rendering, hardware thermals, field INP and representative load are unmeasured. Accessibility evidence consists of targeted Playwright and axe checks and should be complemented by actual assistive technology review.

See [the acceptance report](FINAL_ACCEPTANCE_REPORT.md), [deployment guide](DEPLOYMENT.md), and [release checkpoint](PHASE_09_PROGRESS.md).
