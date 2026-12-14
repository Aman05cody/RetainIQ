# Technical interview questions and answers

1. **Why use average precision as well as ROC AUC?** Average precision summarizes precision across recall and is sensitive to positive prevalence. ROC AUC measures ranking between positives and negatives. Neither alone establishes calibration.
2. **Why hold out calibration data?** Fitting calibration on scores from the training fit can learn overconfidence from the same observations. RetainIQ separates fitted preprocessing, threshold selection and the final report.
3. **What does a SHAP value mean here?** It is a contribution relative to a model baseline under the explainer's assumptions. Inspect the stored output scale before interpreting a numerical value. It is evidence about model behavior.
4. **What does the PCA map preserve?** Large-variance directions of the fitted feature representation. Two neighbors may differ on omitted directions. Centroids and orientation are fixed to the analytic fit.
5. **How do you prevent cross-tenant access?** The API verifies the user and account scope, links resources by tenant, sets a transaction-local subject and role, and uses PostgreSQL RLS. An isolated-db test exercises own-tenant and outsider cases.
6. **How do you avoid duplicate checkout events changing entitlements twice?** Verify raw bytes and time before parsing, then record each Stripe event ID and its state transition in the same transaction. Ignore stale updates. Keep this route test-only.
7. **Why use bounded analytical Copilot tools?** RetainIQ can compute traceable results locally and keep user data out of the prompt. The model can order known response sections after strict validation.
8. **What is the drift alert response?** Compare coverage, sample sizes and acquisition changes first. A threshold suggests investigation. True performance drift needs matured and verified labels.
9. **How would you ship a new model?** Compare validation guardrails on compatible inputs and lineage, review operational constraints, record approval, switch a staged pin and recheck readiness. Retain the previous artifacts and configuration.
10. **How do your benchmarks translate to production?** They describe a bounded local machine and a public snapshot. Production needs its own workloads, hosting limits, real outcomes and load tests.
