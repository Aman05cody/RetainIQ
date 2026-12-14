# Business metrics dictionary

Central definitions live in [business.py](../analytics/bi/business.py). Start with a single authorized scored import and apply the same dimension filters to numerators and denominators. Undefined averages and proportions return null. Counts and sums on empty cohorts return zero.

| KPI | Definition and input | Unit and interpretation |
| --- | --- | --- |
| Customers | Count unique references at current run grain | Customers. Never stack successive runs. |
| Observed churn / retained proxy | Count True / False source labels | Benchmark labels. False does not establish current account status. |
| Observed churn proportion | True labels divided by known labels | Snapshot proportion. No monthly period. |
| Total / average / median listed monthly charges | Sum cent-precision charges; divide by known charges for mean; median among known values | Source charge units, unspecified currency. |
| Cumulative recorded charges | Sum known total charges and expose count of known values | Source units. No dated receipts. |
| Risk distribution and high risk | Count each frozen band; high and critical form high risk | Customers. Four-level bands differ from the configured risk matrix cut. |
| Value tiers and high value | Cohort charge cutoffs; high and premium form high value | Customers. Tiers stay frozen under filters. |
| Mean propensity | Equal-weight average of known frozen scores | Cross-sectional benchmark score. |
| Exposure proxy | Sum propensity × monthly charge; report matched pair count | Weighted source units. No validated forecast or monthly loss. |
| Segment share and financial contribution | Segment count / total count; segment listed charges / total listed charges | Shares of run scope. |
| Priority distribution | Exposure rank in first 5%, next 15%, or remaining, rounded up at cumulative cut | Benchmark review ordering. No calibrated intervention value. |
| Budget utilization and ROI | Cost / allowed budget and modeled net gain / modeled cost | Assumption-only ratios from [scenario planning](RETENTION_OPTIMIZATION.md). |

Use [the generated report](BUSINESS_INTELLIGENCE_REPORT.md) for the measured run and [SQL](../analytics/sql/phase5/04_benchmark_business_intelligence.sql) for independent checks and window-based exposure concentration.
