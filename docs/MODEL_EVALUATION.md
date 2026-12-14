# Measured benchmark model evaluation

Frozen version `4fd18808f1e672d0`. Training n = 4,225, calibration n = 704, decision validation n = 705, and held-out n = 1,409.

## Candidate comparison

| Candidate | Features | Weighted | CV AP mean ± SD | Validation AP | ROC-AUC | Brier | Selected probability map | Search and refit (s) |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- | ---: |
| dummy | baseline | no | 0.2653 ± 0.0005 | 0.2652 | 0.5000 | 0.1949 | raw | 1.05 |
| logistic | engineered | no | 0.6465 ± 0.0313 | 0.6702 | 0.8428 | 0.1352 | raw | 82.69 |
| forest | baseline | yes | 0.6516 ± 0.0312 | 0.6507 | 0.8448 | 0.1367 | sigmoid | 82.66 |
| xgboost | engineered | no | 0.6577 ± 0.0311 | 0.6758 | 0.8495 | 0.1328 | raw | 10.64 |
| lightgbm | engineered | no | 0.6587 ± 0.0304 | 0.6698 | 0.8499 | 0.1337 | raw | 12.65 |

### Best search parameters

- **dummy** — `{}`. Fold AP 0.2651, 0.2651, 0.2651, 0.2651, 0.2663.
- **logistic** — `{"C": 1.0, "l1_ratio": 0.0}`. Fold AP 0.6901, 0.6435, 0.6609, 0.6308, 0.6070.
- **forest** — `{"max_depth": 11, "max_features": 0.65, "min_samples_leaf": 20, "min_samples_split": 16, "n_estimators": 100}`. Fold AP 0.6975, 0.6555, 0.6532, 0.6406, 0.6110.
- **xgboost** — `{"colsample_bytree": 0.7, "learning_rate": 0.1, "max_depth": 3, "n_estimators": 90, "reg_lambda": 5.0, "subsample": 1.0}`. Fold AP 0.7097, 0.6601, 0.6455, 0.6441, 0.6290.
- **lightgbm** — `{"colsample_bytree": 0.7, "learning_rate": 0.025, "max_depth": 5, "min_child_samples": 45, "n_estimators": 210, "num_leaves": 12, "reg_lambda": 1.0}`. Fold AP 0.7085, 0.6619, 0.6442, 0.6503, 0.6282.

## Selection and calibration

Require AP above dummy, shortlist within .008 validation and .025 CV AP; keep Brier within .005, then prefer fewer operational components, stability and latency. Selected **logistic** with **engineered** features.
XGBoost led decision-validation AP. The gap to logistic regression was within the predeclared tolerance. The simpler competitive model supports compact artifacts and a direct linear raw-scale explanation.

| Method | Brier | Log loss | ECE (10 bins) |
| --- | ---: | ---: | ---: |
| raw | 0.135186 | 0.420319 | 0.028954 |
| sigmoid | 0.135380 | 0.420651 | 0.026603 |
| isotonic | 0.135634 | 0.485372 | 0.029005 |

The predeclared Brier-first criterion retained **raw**.

### Validation operating modes

| Mode | Threshold | Flagged | Precision | Recall | F1 | F2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| balanced | 0.340202 | 245 | 0.5592 | 0.7326 | 0.6343 | 0.6898 |
| capacity | 0.523972 | 141 | 0.6879 | 0.5187 | 0.5915 | 0.5456 |
| cost | 0.532707 | 136 | 0.6985 | 0.5080 | 0.5882 | 0.5373 |
| precision | 0.698779 | 56 | 0.8393 | 0.2513 | 0.3868 | 0.2923 |
| recall | 0.184981 | 360 | 0.4694 | 0.9037 | 0.6179 | 0.7626 |

Frozen mode **balanced** uses **0.340202**, which maximized decision-validation F1 under the documented tie policy.
Operational band cutoffs are 0.1910, 0.5236, 0.7281.

## Final held-out evaluation

| Metric | Estimate | Bootstrap 95% interval |
| --- | ---: | ---: |
| accuracy | 0.7757 | — |
| ap | 0.6619 | 0.6173–0.7057 |
| balanced_accuracy | 0.7620 | — |
| brier | 0.1339 | 0.1263–0.1423 |
| ece10 | 0.0192 | — |
| f1 | 0.6343 | — |
| f2 | 0.6898 | — |
| log_loss | 0.4082 | — |
| mcc | 0.4858 | — |
| pr_auc | 0.6609 | — |
| precision | 0.5592 | — |
| recall | 0.7326 | — |
| roc_auc | 0.8522 | 0.8320–0.8707 |
| specificity | 0.7913 | — |

| Observed → Predicted | No | Yes |
| --- | ---: | ---: |
| No | 819 | 216 |
| Yes | 100 | 274 |

AP uses recall-increment weighting. PR AUC uses trapezoidal interpolation. Bootstrap intervals use 800 stratified replicates and describe conditional uncertainty for the frozen model and benchmark.

### Held-out subgroup diagnostics

| Group | n | positives | Precision | Recall | FPR | FNR | ECE | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gender=Female | 686 | 183 | 0.5789 | 0.7213 | 0.1909 | 0.2787 | 0.0280 | 0.1310 |
| gender=Male | 723 | 191 | 0.5420 | 0.7435 | 0.2256 | 0.2565 | 0.0260 | 0.1367 |
| senior_citizen=0 | 1188 | 283 | 0.5543 | 0.7208 | 0.1812 | 0.2792 | 0.0159 | 0.1236 |
| senior_citizen=1 | 221 | 91 | 0.5738 | 0.7692 | 0.4000 | 0.2308 | 0.0929 | 0.1895 |

The senior subgroup has higher false-positive and calibration error in this run. These exploratory slices do not establish model fairness or the cause of the gap.

## SHAP, example inference and cost of execution

Global sample n = 128. Scale **raw_log_odds**. Grouped reconstruction residual was 1.78e-15. Highest mean absolute values were tenure months (0.856), contract commitment (0.561), internet service (0.523), tenure band (0.384), contract tenure (0.281).

One verified validation row scored **0.2068** with **moderate** risk and class **0**. Its raw baseline was -1.3402; its raw output was -1.3446. Changing the example contract while holding the listed charge fixed changed the score by -0.1221. This is model sensitivity.

| Measurement | Observed |
| --- | ---: |
| Run before tracking | 240.82 s |
| One customer, average | 178.53 ms |
| 256 customers, average | 242.65 ms |
| First explanation | 2,509.31 ms |
| Warm single explanation, average | 578.82 ms |
| Compressed model bundle | 9,342.00 bytes |
| Process RSS sample | 305.10 MiB |

CPU timings were measured in the shared Linux execution environment. RSS is a point measurement, not peak memory.

MLflow experiment `390707092481596755`, parent run `f7575c5f1bee4dbca0f32eeacba7a236`.
Full metrics, threshold sweep, fold results, ten figures and examples are in `artifacts/retainiq-ml/4fd18808f1e672d0/`.

See [training](MODEL_TRAINING.md), [SHAP](EXPLAINABLE_AI.md), and the [model card](MODEL_CARD.md).
