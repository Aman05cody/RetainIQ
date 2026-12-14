# Power BI

Phase 2 provides reproducible demo CSV exports, verified source lineage, and a documented relationship model. See the [ETL guide](../docs/ETL_PIPELINE.md) for export commands and the [SQL analytics guide](../docs/SQL_ANALYTICS.md) for key, cardinality, field and currency semantics. Dashboard authoring and hosted refresh belong to a later phase.

## Phase 5 export package

`data/reports/bi/powerbi/` holds ten CSVs and a checksum manifest. Use one export run at a time. Merge customer profiles with customer-segment assignments on `customer_ref` in Power Query and, if required for simultaneous slicing, merge the risk category from benchmark predictions into the same customer dimension. Segment and risk dimensions then use one direction to customer attributes. Reference that dimension to the financial, score, exposure and priority facts using the opaque reference. Each currently has one row per customer. Keep the aggregate executive and scenario tables separate. Avoid multiple active paths and per-customer joins to the aggregate scenario table.

- Set `customer_ref`, `segment_id`, tier, and risk keys as text. Use integer for tenure and rank, fixed decimal for listed charges, and decimal for propensity, percentile, exposure, and ratios. Treat observed churn as logical, and currency as nullable text.
- Suggested DAX for dimension-filtered facts: `Customers = DISTINCTCOUNT(CustomerProfiles[customer_ref])` and `Listed Monthly Charges = SUM(CustomerFinancials[monthly_charges])`.
- Suggested DAX for benchmark outcomes: `Observed Churn Proportion = DIVIDE(CALCULATE(COUNTROWS(BenchmarkPredictions), BenchmarkPredictions[observed_churn] = TRUE()), COUNTROWS(FILTER(BenchmarkPredictions, NOT(ISBLANK(BenchmarkPredictions[observed_churn])))))`.
- Suggested DAX for exposure: `Benchmark Exposure Proxy = SUM(FinancialExposure[exposure_proxy])`. Label the visual with unknown currency and the benchmark score semantics.
- Use default executive and scenario CSVs for fixed-scope reconciliation or disconnected cards. Recalculate live measures against filtered fact tables. See [metric semantics](../docs/BUSINESS_METRICS_DICTIONARY.md).

These exports are prepared for a future Power BI build. The Phase 5 run verified export structure and checksums against the source. Power BI Desktop validation and PBIX authoring are scheduled separately.

## Phase 9 authoring kit

The package remains the frozen, pseudonymous IBM Telco benchmark. Use the complete folder from one run. Independent SQLite aggregation verifies ten file checksums, one-to-one customer keys, executive totals, segment contributions, and scenario ROI.

```powershell
python powerbi/reconcile.py --export-folder data/reports/bi/powerbi
```

The verified cohort has 7,043 customers, 1,869 observed churned and 5,174 observed retained. Recorded monthly charges total 456,116.60 source units. The exposure proxy totals 141,203.0312 source units. Exposure multiplies recorded charges by calibrated benchmark propensity. Amounts do not have a verified currency or future horizon.

### Import and refresh

1. In Power BI Desktop, create a text parameter `ExportFolder` in **Transform data → Manage parameters**. Enter the export directory's absolute path, with a trailing directory separator.
2. Create a blank query named `RetainIQ`. Paste [RetainIQ.pq](RetainIQ.pq) into Advanced Editor. Disable load for this record query. Create a separate query for each output table using an expression such as `= RetainIQ[DimCustomer]`.
3. Disable automatic relationship detection. Configure the relationship directions below. Set the formats in the measure guide. Create each measure in [measures.dax](measures.dax) separately using **Modeling → New measure**.
4. Import [model_evaluation.csv](model_evaluation.csv) as `ModelEvaluation`. Use Text for version, fingerprint, cohort and metric. Set value to Decimal number and **Do not summarize**. Link the model version.
5. Import [RetainIQ.theme.json](RetainIQ.theme.json) with **View → Themes → Browse for themes**. Follow the layouts below. Reconcile the unfiltered visuals against the script results.
6. Refresh after replacing the entire folder with a single approved export run. Revalidate file checksums, benchmark and model versions, and the output audience. Use separately authorized tenant-specific exports for private workspaces. The supplied kit contains only the public benchmark.

| Table | Key and grain | Direction and use |
| --- | --- | --- |
| DimCustomer | One opaque customer reference | One-to-many, single direction to all customer-level facts on customer_ref. The current snapshot gives each customer at most one row per fact. |
| DimContract | One contract label | One-to-many to DimCustomer on contract. |
| DimSegment | One fitted segment ID | One-to-many to DimCustomer on segment_id. |
| DimRisk | One model risk band | One-to-many to DimCustomer on risk_category. Sort band labels by ordinal. |
| DimModelVersion | One model version | One-to-many to FactPrediction and ModelEvaluation on model_version. |
| FactPrediction | One frozen score and recorded outcome per customer | Keep labels Boolean and propensities Decimal. |
| FactCustomerFinancial | One financial snapshot per customer | Use fixed decimal for charges and nullable text for currency. |
| FactFinancialExposure | One score-weighted proxy and quadrant per customer | Use Decimal for exposure and text for quadrant. |
| FactRetentionPriority | One record per customer in the exported priority mode | Keep priority rank as an integer. Ranks are ordinal and have no meaningful total. |
| FactRetentionScenario | One row per alternative assumption set | Disconnected. Use single-select scenario_row. |
| AuditExecutive | One fixed-scope reconciliation row | Disconnected, for reconciliation of unfiltered data. |
| ModelEvaluation | One metric per model and frozen holdout | Imported from the included companion CSV. |

The snapshot has no genuine event dates for time intelligence. Use export metadata for refresh provenance.

### Measure context

| Measure | Interpretation, relationship and example |
| --- | --- |
| Total Customers | Distinct DimCustomer references under segment, contract or risk filters. Use as a portfolio count. Model-only filters change score coverage and leave the base count unchanged. |
| Observed Churned / Retained | Count FactPrediction records with explicit Boolean outcomes. These follow customer and model filters. Blank outcomes count toward neither. Use on a contract comparison. |
| Known Outcome Count and Observed Churn Proportion | Add the two observed counts for the denominator. Use safe division and show the denominator alongside a churn bar chart. This is a cross-sectional observation. |
| Average Monthly Charges and Recorded Monthly Charges | Average or sum present FactCustomerFinancial charges through DimCustomer. Compare segments in source units. Missing charges are excluded. |
| High-Risk Customers | Intersect the active customer risk filter with high and critical, then count scored customers. Model-version selection applies to the scores. |
| High-Value Customers | Intersect the active tier with high and premium, then count customers. Use in a portfolio or segment summary. Classifications are charge-based. |
| Average Predicted Propensity | Mean available score through the customer and model relationships. Compare with observed churn while labeling the quantities separately. |
| Financial Exposure Proxy | Sum the exposure fact under customer filters. Show source units and the benchmark proxy label. |
| Segment Exposure Contribution | Divide segment exposure by the all-segment exposure within the remaining filters. Use a ranked segment share chart. |
| Risk-Value Classification Count | Count customer exposure rows grouped by quadrant or by dimension band and tier. Show unknowns separately rather than dropping coverage silently. |
| Scenario Expenditure / Net Benefit | Show modeled cost and benefit after cost only when a single disconnected scenario is selected. Never sum alternative scenarios. |
| Scenario ROI | Divide modeled net benefit by spend for one scenario. A zero spend yields blank. Display alongside budget, effectiveness and capacity assumptions. |

### Report pages

| Page | Layout |
| --- | --- |
| Executive Overview | Customer, observed churn, high-risk and exposure cards above ranked contract/segment charts. Include scope and known-label coverage. |
| Customer Churn Intelligence | Pair churn proportions and known-label counts by contract. Show risk band counts in band order. |
| Customer Segmentation | Show segment size and mean tenure on the left. Put a risk-by-value matrix and ranked segment contribution chart on the right. |
| Revenue and Financial Exposure | Separate recorded charges from estimated exposure. Show segment-level totals and a customer-level detail table using governed references. |
| Retention Strategy | Use a single-select scenario slicer, spend, net benefit and ROI. Place all assumptions beside outcomes. Add a review table for ranked customers. |
| Machine Learning Performance | Show the model version and dataset fingerprint beside ROC AUC, average precision, Brier score and calibration error for the frozen holdout. |

Power BI Desktop and hosted refresh were unavailable. The CSV reconciliation ran locally. DAX execution inside Power BI and PBIX authoring remain unverified.
