# SQL analytics and Power BI shape

Queries live under [analytics/sql](../analytics/sql). Each `psql` file takes `import_id` as a quoted UUID variable. Run the collection as an authorized database login. Keep each analysis on a single import so repeat observations do not inflate customer counts.

| Query file | Business use and SQL technique |
| --- | --- |
| [01_portfolio.sql](../analytics/sql/01_portfolio.sql) | Count customers and active-proxy, churned, unknown outcomes. Calculate observed proportion on labeled records. Use conditional aggregates, quartiles, and currency groups to describe charges and observed churn-associated monthly charges. |
| [02_segments.sql](../analytics/sql/02_segments.sql) | Compare contract, tenure, internet service, billing preferences and demographics. Build tenure buckets with CASE and a CTE. GROUP BY forms each segment, and HAVING limits small groups where indicated. |
| [03_service_and_value.sql](../analytics/sql/03_service_and_value.sql) | Measure service adoption among eligible accounts. Rank charges within currency groups using DENSE_RANK, mark a high-value group with PERCENT_RANK, and join a grouped subquery to compare accounts with average charges. |

The analytics view joins the subscription and financial projections on tenant, import, snapshot and customer. A LEFT JOIN retains accounts even when the outcome is unknown. `AVG(observed_churn::integer)` equals observed churn labels divided by non-NULL labels. The active proxy is the source label False. The result is a benchmark proportion and has no calendar-period rate interpretation. Monthly charges associated with observed churn describe these rows' source charges. A future prediction-based risk measure needs approved forward-looking probabilities, defined horizons, and known currency. Neither cohort analysis nor historical trend queries have a valid date field in the benchmark.

For a Windows PowerShell session with local `psql` and `$run.import_id` from the [ETL guide](ETL_PIPELINE.md):

```powershell
Get-ChildItem analytics/sql/*.sql | Sort-Object Name | ForEach-Object {
    psql -h 127.0.0.1 -p 55432 -d retainiq -U retainiq_local_etl -W -v ON_ERROR_STOP=1 -v "import_id=$($run.import_id)" -f $_.FullName
    if ($LASTEXITCODE -ne 0) { throw "Query failed: $_" }
}
```

## Export model

| File | Key and relationship |
| --- | --- |
| `customer_dimension.csv` | `customer_id` is unique in one export. Relate 1:* to subscription dimension using the same key. |
| `subscription_dimension.csv` | `feature_snapshot_id` is unique. Includes customer, subscription, demographics and service attributes. The CSV carries the import ID. |
| `customer_financials.csv` | One row per snapshot. Relate its `feature_snapshot_id` to subscription dimension. Convert charge columns to fixed decimals. |
| `observed_churn.csv` | At most one row per snapshot. Convert `observed_churn` values `t` and `f` to logical. Relate by snapshot key. |
| `prediction_fact.csv` | Future 1:* from subscription dimension by snapshot key. The Phase 2 file contains headers only because there are no model predictions. |
| `manifest.json` | Demo classification, verified import and source IDs, and exported file checksums. |

Import one export folder as a unit. Configure filter direction from customer to subscription and from subscription to facts. Leave empty date values blank. Add a calendar dimension only after obtaining genuine dated source observations. The data model is an export-ready foundation for a future Power BI dashboard.
