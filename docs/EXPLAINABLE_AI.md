# SHAP explanations

Shapley values allocate the difference between an output and a reference by averaging the marginal contribution of a feature over possible feature coalitions. The SHAP implementation uses a linear explainer with a training reference for logistic regression and exact Tree SHAP with path-dependent background for supported trees. The explaining function receives the exact fitted, transformed model inputs.

One-hot dimensions are grouped by summing signed contributions back to their originating field. This preserves local additivity. For a record, raw output = baseline + Σ grouped contributions. The code compares this sum to the same model's margin or probability and checks the numerical residual. The family determines the explained scale, which is positive-class raw probability for a forest and log-odds for logistic/XGBoost/LightGBM. A sigmoid or isotonic calibration map applies downstream to the raw probability. Raw-space SHAP values therefore cannot be interpreted as calibrated probability-point increments.

Use the global mean absolute grouped contribution, beeswarm and dependence plot to see direction, distribution and changing response. Start a single account explanation with the waterfall baseline and inspect positive and negative group contributions. The dependence chart describes one numeric feature in the fitted model. It cannot isolate causal effects or distinguish correlated proxies. A what-if request validates the changed attributes, runs the same pipeline, and returns before/after scores and explanations. It compares model sensitivity under two inputs while holding other supplied inputs fixed.

See the [model evaluation](MODEL_EVALUATION.md) for the explanation scale, numerical check, and measured global findings of the benchmark bundle.
