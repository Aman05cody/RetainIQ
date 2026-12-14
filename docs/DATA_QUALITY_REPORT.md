# Data quality report

## Recorded run

On 2026-12-12, the pinned IBM Telco CSV yielded **7,043 records and 21 source columns**. The source SHA-256 is `16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91`. The cleaned CSV SHA-256 is `edf8c81dc6a9aeaeeceb794bf1b2f1934ebfe53f4850bc9514d99ab22b414dee`.

| Measure | Measured result |
| --- | ---: |
| Accepted rows | 7,043 |
| Invalid or excluded rows | 0 |
| Exact or normalized duplicate rows | 0 |
| Whitespace cells normalized | 11 |
| Categorical or identifier case changes | 0 |
| Missing total charges, before and after | 11 |
| Missing values for every other field | 0 |
| Observed label Yes | 1,869 |
| Observed label No | 5,174 |
| Observed churn proportion | 26.54% |
| Majority to minority labels | 2.77 to 1 |
| Mean monthly charges | 64.76 source units |
| Median monthly charges | 70.35 source units |
| Monthly charge range | 18.25 to 118.75 source units |
| Monthly charges associated with observed churn labels | 139,130.85 source units |
| Tenure range | 0 to 72 months |

The 11 blank strings in total charges were preserved as NULL after trimming. All occurred at zero tenure. The label counts are cross-sectional. The data supports descriptive SQL and BI testing, with model use contingent on the limitations and fairness policies in the [data dictionary](DATA_DICTIONARY.md).

## Regenerate

Run the [acquisition and prepare commands](ETL_PIPELINE.md). Complete distributions, category cardinalities, feature-by-feature missingness, changes, exclusions, and limitations are written to `data/reports/ibm-telco-churn/quality.md` and `quality.json`. The acquisition manifest is next to the raw CSV. Local reports and dataset rows are Git-ignored. The Git-tracked summary above contains aggregate results only.
