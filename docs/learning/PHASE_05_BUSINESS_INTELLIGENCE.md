# Phase 5 learning guide

## Reproduce in Windows PowerShell

Run from the repository root with Python 3.11 and uv. Regenerate the verified source and split if missing with [Phase 3 setup](PHASE_03_DATA_SCIENCE.md), then use the frozen [Phase 4 model](../MODEL_CARD.md).

```powershell
$env:PYTHONPATH = (Resolve-Path backend).Path
if (-not $env:RETAINIQ_BI_REFERENCE_KEY) {
    $env:RETAINIQ_BI_REFERENCE_KEY = [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")
}
uv sync --project backend --locked --group data --group analysis --group modeling
uv run --project backend --locked --group data --group analysis --group modeling python -m analytics.bi.run --model-version 4fd18808f1e672d0
uv run --project backend --locked --group data --group analysis --group modeling python -m retainiq.analysis.notebooks --phase 5
uv run --project backend --locked --group data --group analysis --group modeling python -m pytest backend/tests ml/tests analytics/bi/tests
```

Use the same private key in the current environment to reproduce references for a given import. Never log it. The default output is `data/reports/bi/`; the optional CLI flags include `--risk-threshold`, `--value-quantiles`, `--budget`, `--capacity`, `--effectiveness`, `--margin`, `--monthly-survival` and eligible segment/contract filters. The helper `--help` lists the full contract.

For live local PostgreSQL, provision an authorized benchmark import and separate local admin as in the [ETL guide](../ETL_PIPELINE.md). On a fresh database apply all migrations using that guide. On an existing Phase 2 database apply only the new Phase 5 migration once as admin. Example for a native local PostgreSQL installation:

```powershell
psql -h 127.0.0.1 -p 55432 -U retainiq_admin -W -d retainiq -v ON_ERROR_STOP=1 -f supabase/migrations/20261213000100_benchmark_intelligence.sql
$env:RETAINIQ_ANALYSIS_IMPORT_ID = $run.import_id
uv run --project backend --locked --group data --group analysis --group modeling python -m analytics.bi.run --model-version 4fd18808f1e672d0 --import-id $env:RETAINIQ_ANALYSIS_IMPORT_ID
```

Set `DATABASE_URL` to the Phase 2 authorized **demo operator** credential, and `RETAINIQ_TEST_ADMIN_DSN` to the local disposable test administrator. Set `RETAINIQ_ML_VERSION` to the frozen model version to enable full regression checks. The SQL command in [metrics](../BUSINESS_METRICS_DICTIONARY.md) takes the run UUID printed by the CLI.

## Walk through the code

```mermaid
flowchart LR
  A[Verified source and training reference] --> B[Weighted feature space]
  B --> C[Compare clustering algorithms]
  B --> D[Fit PCA]
  C --> E[Nearest center assignment]
  F[Frozen Phase 4 scores] --> G[Join observed and scored attributes]
  E --> G
  D --> H[Pseudonymous 3D map]
  G --> H
  G --> I[KPIs and SQL export]
  G --> J[Priority and planning]
  J --> K[Human review]
```

1. In [segmentation.py](../../analytics/bi/segmentation.py), `mixed_features` maps only allowlisted attributes into numeric, nominal and binary blocks. Median and categorical fits happen on the reference. Scaling makes inputs comparable, and weighting controls accidental double-counting of many one-hot features. As dimension increases, distances can concentrate and make neighborhoods less informative.
2. `fit_clusters` compares a K-Means grid with hierarchical and density diagnostics. K-Means assigns to a centroid, the vector average of a group. Examine inertia, silhouette and the dendrogram. Then locate the filter on reference size and resampling ARI. A higher silhouette with many tiny groups or noise can be harder to operationalize. See [actual clustering results](../BUSINESS_INTELLIGENCE_REPORT.md).
3. `project` transforms new records through the stored scaler and PCA encoder. An eigenvector points in one covariance direction. Its eigenvalue measures variance there. Divide each eigenvalue by the total for explained variance. Read the scree and loading charts together. The 3D layout trades information for readability.
4. In [business.py](../../analytics/bi/business.py), `metrics` uses known-label and known-charge denominators. `risk_value` chooses descriptive quadrants. `rank` separates exposure and balanced scoring objectives. A queue prioritizes attention, while predictive analytics estimates a label propensity. Causal ML would instead estimate the incremental effect of sending an offer versus withholding it under a credible identification design.
5. `scenario_factor` discounts assumed contribution across months. `budget_plan` filters eligible records, computes assumed value, removes nonpositive net benefits, and uses floor(budget/cost) and contact capacity. Greedy selection is exact in this fixed-cost case. With varying costs, knapsack seeks a feasible combination rather than a simple prefix. Sensitivity analysis shows how decisions respond to assumptions.
6. [Customer 360](../CUSTOMER_360.md) joins scope, subscriptions, charges, observed outcomes, frozen scores, explanation and priority. The report and [Power BI model](../../powerbi/README.md) use an explicit single-run grain. Shared metric definitions and independent SQL checks help a dashboard remain interpretable under filters.

## Exercises and interview checks

| Question or exercise | Answer or diagnostic |
| --- | --- |
| Why can IDs be unique yet useless for clusters? | Their distances have no business meaning and may disclose identity. Inspect the allowlist. |
| Why seed K-Means++ and resample? | Initialization can land in a different local solution. ARI on shared points separates stability from arbitrary label numbering. |
| Why might DBSCAN look stronger on silhouette? | Noise is excluded from its silhouette, and tiny retained groups can be compact. Check coverage and assignment needs. |
| Why can a high-variance PCA direction be a weak business decision signal? | Variance describes the transformed inputs. It does not measure label, treatment effect, or profit relevance. |
| Can t-SNE or UMAP replace a fitted projection directly? | Validate reproducibility, out-of-sample transform and geometry before choosing one. |
| Could tenure stand in for a purchase date? | It is a duration in an undated cross section. RFM needs actual dates and transactions. |
| Recompute one matrix quadrant in Pandas. What is its denominator? | Filter one run by threshold and value; use known outcomes for observed proportions. |
| Double the contact cost. Why can an apparently strong ROI disappear? | Fewer positive-net records qualify and a fixed budget funds fewer contacts. The modeled benefit depends on assumed effectiveness. |
| What protects the dashboard from stale duplicate scores? | Use one versioned import/run and scoped membership. The database enforces uniqueness. |
| Why is a SHAP-based support suggestion subject to review? | Attribution explains how a fitted model used fields. It cannot show that outreach changes the outcome. |

Common errors include fitting on outcome-related fields, interpreting PC axes as product metrics, mixing model versions, averaging subgroup rates with equal weights, treating a cross-sectional score as a monthly probability, and treating assumed scenario ROI as observed. The [generated report](../BUSINESS_INTELLIGENCE_REPORT.md) and notebooks 16–22 contain the measured examples.
