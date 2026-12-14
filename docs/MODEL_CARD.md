# RetainIQ benchmark model card

| Item | Description |
| --- | --- |
| Frozen version | `4fd18808f1e672d0` |
| Model | Elastic-net implementation of logistic regression with L2 mix, C = 1.0, l1_ratio = 0.0, and engineered features |
| Target | IBM Telco publisher label Yes (1) vs. No (0) |
| Intended use | Educational benchmark ranking, calibration study, model validation, offline SHAP and what-if demonstrations |
| Dataset | Verified 7,043-row IBM customer snapshot from Phase 2, using Phase 3 customer partitions |
| Evaluation | Five-fold training search, separate calibration fit and decision validation, followed by final evaluation on the frozen 1,409-record test partition |
| Held-out highlights | ROC-AUC 0.8522, AP 0.6619, Brier 0.1339, F1 0.6343. The [measured evaluation](MODEL_EVALUATION.md) includes intervals, all metrics and group counts. |
| Decision configuration | Raw probability after validation comparison with sigmoid and isotonic; balanced validation threshold 0.340202; exploratory quantile bands |
| Runtime | Python 3.11, CPU, locked dependencies, trusted local joblib plus checksums |

The benchmark lacks verified observation times, production sampling provenance, date cutoffs, received revenue, and a future horizon. Features may include snapshot information that would not exist at the beginning of a real prediction window. Supported use is benchmark label propensity. Real-time retention automation, customer treatment, promised churn reductions, missing revenue forecasts, and threshold reuse on a new population require additional evidence.

Demographic predictors were excluded. The model still shows higher false-positive and calibration error in the senior subgroup, and excluded demographics may correlate with service fields. Review subgroup denominators, proxy effects, and calibration before operational use. Avoid exporting identifiers, and disclose that explanations describe model associations. Human review, authorization, monitored data drift, subgroup drift, and independent temporal evaluation are prerequisites for production promotion.

See [training](MODEL_TRAINING.md), [local integrity controls](ML_ARCHITECTURE.md), and [MLflow workflow](MLFLOW_GUIDE.md).
