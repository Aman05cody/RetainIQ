# RetainIQ project pitch

RetainIQ helps a subscription team inspect which accounts are worth reviewing for retention. It combines a verified benchmark dataset, a calibrated propensity model, tenant-scoped operational workflows, financial proxies and a scenario planner. The public experience includes an interactive browser dashboard. The private workspace adds authorized customer records, reporting and jobs.

I can explain and reproduce the data path from a source CSV through validation, PostgreSQL and dashboard metrics. The selected model's frozen holdout ROC AUC was 0.8522, average precision 0.6619 and Brier score 0.1339. These are benchmark metrics. We do not have prospective outcomes for a production churn horizon or randomized treatment assignment, so I would validate both before using the probabilities or simulated budget in a real campaign.

**Role-specific angle**

- Data scientist: explain why calibration, threshold tuning and final evaluation use separate observations.
- ML engineer: trace immutable artifact hashes, bounded inference, scoped telemetry and review-only activation.
- Data analyst: reconcile charge totals, denominators, exposure and Power BI relationships.
- AI engineer: explain the fixed tools, trusted computation and constrained Groq ordering response.
- Software engineer: trace Next.js server boundaries, Supabase JWT verification, RLS, and the idempotent job queue.
