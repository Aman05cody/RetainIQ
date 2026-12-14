# Machine learning architecture

```mermaid
flowchart LR
  A[Verified Phase 2 data and Phase 3 split] --> B[Training folds]
  B --> C[Stateless features and fold-fit preprocessing]
  C --> D[Model candidates]
  D --> E[Calibration subset]
  E --> F[Decision validation and model selection]
  F --> G[Frozen bundle checksum]
  G --> H[Held-out benchmark evaluation]
  G --> I[Local registry and Python inference]
  I --> J[Optional grouped SHAP and what-if]
  H --> K[MLflow and reports]
```

| Module under `ml/` | Responsibility |
| --- | --- |
| `config.py`, `dataset.py` | Immutable experiment settings, Phase 2–3 lineage and verified split, calibration subdivision. |
| `preprocessing.py`, `models.py` | Shared feature contract, candidate construction, fold-local transformations and bounded search. |
| `calibration.py`, `thresholds.py`, `evaluation.py` | Calibrators, validation operating policies, metrics, confidence intervals and fairness diagnostics. |
| `train.py`, `figures.py`, `tracking.py` | Orchestration, diagnostics, and local parent/nested MLflow runs. |
| `registry.py`, `inference.py`, `explain.py` | Integrity-checked artifact retrieval, reusable typed-by-contract prediction, risk, what-if, and on-demand explanation. |

The bundle stores the entire scikit-learn pipeline, selected score map, threshold, risk bands, training-range bounds, and a small transformed training background for a potential linear explainer. Registry folders are immutable, built in staging, and keyed by a 16-character digest of configuration, data/split hashes, important code hashes and dependency versions. Persisted JSON captures the configuration before held-out scoring. The manifest hashes each finished artifact. A checksum detects corruption under a trusted manifest. Joblib deserialization can execute code, so load artifacts only from an operator-controlled registry. Phase 4 is an offline Python engine. Runtime tenant authorization remains an API integration responsibility.

## Input and output

Accept publisher-normalized feature names listed in `features.json` plus optional `customer_id`. Omitted and null predictors are imputed by the fitted pipeline. Unseen categorical strings are treated as missing and surfaced in warnings. At least one usable predictor is required. Invalid types, contradictory service states and unexpected fields return structured errors. Input normalization accepts case variants of known categories. Numeric range warnings compare supported values to training minima and maxima. The batch API preserves order and returns per-record errors, with caps of 10,000 items or 256 with explanations. Example outputs and scenario files are included in the bundle.

Use a loaded `InferenceService` instance across requests and opt into SHAP when needed. No GPU or network is required. See [training setup](MODEL_TRAINING.md) and [the model card](MODEL_CARD.md).
