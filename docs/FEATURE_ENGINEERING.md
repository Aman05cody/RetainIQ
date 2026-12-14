# Candidate feature engineering

The allowlist in [features.py](../backend/retainiq/analysis/features.py) contains contract, tenure, current listed charge, internet type, and service flags. Predefine these transforms independently of outcomes. Apply them only to training examples for development inspection. The examples below are candidates with **unverified prediction-time availability** in this benchmark.

| Feature | Sources and formula | Use, coverage and limitations |
| --- | --- | --- |
| Tenure band | Tenure months in 0–11, 12–23, 24–47, or ≥48 | Lifecycle stage. Missing stays missing. Validate tenure as of score time, since tenure measured at churn could leak. |
| Contract commitment | Contract maps to 0, 12, or 24 nominal months | Encodes listed term, with 0 denoting an open monthly arrangement. It does not give remaining commitment. Missing stays missing. Confirm the active agreement before scoring. |
| Internet adoption | 1 for DSL or fiber, 0 for No | Base service. Missing stays missing. Use the pre-outcome subscription record. |
| Per-service indicators | 1 for Yes and 0 for No or structural non-eligibility | Tracks phone, additional lines, security, backup, protection, support, TV and movies. A missing status becomes null. Preserve the source eligibility field if that distinction matters. Capture planned or active service status as of the cutoff. |
| Service count | Sum of per-service indicators plus internet adoption | Bundle breadth. If any component is missing, so is the count. Base and add-on services receive equal count weight. Service state after cancellation would leak. |
| Monthly charge band | Charges bucketed at 35, 70 and 100 source units | Fixed experimental groupings, independent of this dataset's quantiles. Missing stays missing. Reassess currency and charge comparability on dated data. |
| Charge per adopted service | Monthly listed charge ÷ service count, where count > 0 | Bundle charge intensity, with null for missing or zero denominator. It cannot identify product prices. Confirm billing cutoff and unit before use. |
| Contract × tenure | Contract label joined with tenure band | Candidate interaction between tenure and commitment. Missing input yields null. Higher cardinality may require train-only handling. Both source values must be available at score time. |

The scikit-learn `FunctionTransformer` wraps the stateless transformation. It depends neither on fitting nor on row order. Customer IDs, labels, cumulative charges, and demographics stay outside the transform. Future choice of imputers, encoders, scaling, selection and any learned thresholds belongs inside training folds. Final feature selection is a Phase 4 decision. See the [leakage protocol](LEAKAGE_PREVENTION.md).
