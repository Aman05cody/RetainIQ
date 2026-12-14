# Dataset selection

## Decision

Use **IBM Telco Customer Churn** as the primary Phase 2 benchmark. IBM publishes the exact CSV in its Watson Machine Learning code-pattern repository. The file contains a pseudonymous key, service and contract fields, monthly and cumulative charges, and a binary observed churn label. Its size is practical for local CPU work and exhaustive validation. This release is a published benchmark with unverified real-world origin. Review rights independently before commercial redistribution. The IBM repository declares Apache-2.0 at the pinned revision. The project downloads the source on demand and keeps records out of Git.

- [IBM code-pattern source and dataset link](https://github.com/IBM/telco-customer-churn-on-icp4d/tree/d5371f5d83a446ad5673cbcca3b814b926491f8a)
- [Pinned publisher CSV](https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/d5371f5d83a446ad5673cbcca3b814b926491f8a/data/Telco-Customer-Churn.csv)
- [Pinned repository license](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/d5371f5d83a446ad5673cbcca3b814b926491f8a/LICENSE)

| Criterion | IBM Telco, selected | UCI Iranian Churn | KKBox competition |
| --- | --- | --- | --- |
| Provenance and rights | IBM code-pattern sample, published with an Apache-2.0 repository license. No row provenance or proof of real customers in the pinned CSV. | UCI attributes the dataset to sampling from an Iranian telecom company. The landing page gives CC BY 4.0. | Kaggle competition from KKBox, a music subscription service. Competition-guided data access and usage terms apply. Anonymous download access and independent redistribution rights were unverified. |
| Observations and missingness | Measured 7,043 rows and 21 columns. Eleven whitespace-only cumulative charges, all at tenure zero. | UCI reports 3,150 observations and 13 columns including churn, with no missingness reported. | Membership, transactions, activity logs and labels are separate competition files. Row and missingness counts require inspecting the gated files. |
| Subscription and charges | Contract term, service adoption, tenure, monthly charges and total charges. Currency code absent. Suitable for snapshot SQL and BI. | Tariff and subscription length. Charge amount is ordinal and customer value is a score, so direct monetized SQL metrics are unavailable. | Transactional subscriptions, expiration dates, and payment information make time-based analytics more plausible once terms and schema are confirmed. |
| Target and time | Observed binary churn label. No per-row timestamp, prediction cutoff, horizon, or confirmation of voluntary churn. | Attributes summarize the first nine months. UCI describes churn status at month 12, with a three-month planning gap and no record-level calendar dates for historical cohorts. | The competition defines churn by failure to renew within 30 days after expiration. Transaction and usage timestamps support time-aware features, with greater point-in-time validation effort. |
| CPU and next steps | Fits in memory comfortably. Supports teaching and descriptive BI now. | Small CPU footprint and stronger reported observation/outcome separation for educational modeling, with limited revenue fields. | Larger multi-table processing effort, gated acquisition, and renewal-specific semantics. Evaluate separately if access and terms become available. |

- [UCI Iranian Churn dataset, documentation and license](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset)
- [KKBox competition description, data access and rules](https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge)

The choice favors auditable, reproducible financial and subscription analysis for Phase 2. Keep the IBM data separate from any future behavioral dataset. Production temporal validation depends on authorized point-in-time features, dated outcomes and a documented at-risk cohort. No timestamp, currency, or predictive horizon is inferred from tenure, import dates, or the label.

## Acquire

Run `uv run --locked --group data python -m retainiq.data.cli acquire` from `backend/`. For an offline executor, save the pinned publisher CSV above without editing it and run the same command with `--file "C:\path\Telco-Customer-Churn.csv"`. A byte mismatch or changed raw file fails verification. See the [ETL guide](ETL_PIPELINE.md) for the full workflow.
