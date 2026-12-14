# Benchmark model training

## Objective and features

Estimate P(publisher label = Yes | listed subscription attributes) for an IBM Telco-like cross-sectional sample. Yes is positive and No is negative. The intended population is this benchmark distribution, and a comparable population requires independent validation. The source lacks a prediction cutoff, date history, label maturity and a verified forward horizon. False positives can waste limited outreach and customer attention. False negatives can miss a candidate for a review. These costs are planning inputs.

The baseline allowlist uses tenure, listed monthly charges, contract, internet type, and phone and internet service adoption fields. The augmented profile adds the predetermined [Phase 3 transformations](FEATURE_ENGINEERING.md). Raw identifiers, row ordinals, labels, cumulative charges, demographics, partner/dependents, and billing preference/payment type stay outside the predictors. Cumulative charges may include post-cutoff information. Current snapshot features still need verified production timing, and additional predictors need a new validation design. Gender and senior status are used only in held-out diagnostic slices. Remove a candidate from this allowlist through development CV and domain reasoning before opening an untouched holdout.

## Experimental procedure

Phase 3 fixed 4,225 training, 1,409 validation, and 1,409 held-out customers. The original validation set divides into 704 for calibration fitting and 705 for selection, calibration comparison and thresholds. The estimator and learned transformations fit on training only. The first four candidates in each family use the same parameter draw to compare baseline/engineered features and no adjustment/weighting. Additional deterministic random draws explore bounded family-specific ranges. Five stratified folds per trial record AP, ROC, Brier, AP stability and per-fold duration. Every fold clones the pipeline, fits numeric medians and one-hot categories only on the fit fold, and scales only for logistic regression. Missing categories get a sentinel; one-hot treats categories outside the fitted vocabulary as an all-zero encoding if one reaches that stage.

| Family | Mechanism, knobs and trade-offs |
| --- | --- |
| Dummy prior | The constant training prevalence provides a ranking and probability baseline. |
| Elastic-net logistic | Minimize cross-entropy plus a mixture of L1 and L2 penalties. C controls inverse regularization strength and l1_ratio the penalty mix. It is fast, stable and explainable on log-odds, with limits on nonlinear relationships. |
| Random forest | Fit bootstrapped trees with random candidate features at splits. Average probabilities. Depth, leaf and split minima, feature count and number of trees trade variance against bias and runtime. |
| XGBoost | Sequentially add regularized trees using first- and second-order loss information. CPU histogram binning, depth, tree count, shrinkage, sampling and L2 control complexity. |
| LightGBM | Histogram-based gradient boosting with leaf-wise growth. Bound depth and leaves, require sufficient examples per leaf, and tune rate, tree count, feature fraction and regularization. Leaf-wise fitting may overfit small leaves. |

The ~27% positive class makes prevalence a meaningful accuracy warning. Compare no weighting, balanced class weights for logistic/forest, and a fixed 2.5 positive-class multiplier for boosters. The latter is an experimental configuration, not a fitted population prior. Weighting can shift decision trade-offs and probability reliability, so validate all scores on unweighted records. SMOTE interpolates minority examples, which can corrupt one-hot or categorical service states. This experiment uses weighting only, without over/undersampling. Iteration counts bound compute; no early stopping uses the calibration or test subset.

## Reproduce on Windows

From the repository root with uv and Python 3.11.18. Acquire/prepare the Phase 2 inputs and regenerate the Phase 3 split first if those artifacts are absent. Follow the [Phase 3 instructions](learning/PHASE_03_DATA_SCIENCE.md).

```powershell
$env:PYTHONPATH = (Resolve-Path backend).Path
uv sync --project backend --locked --group data --group analysis --group modeling
uv run --project backend --locked --group data --group analysis --group modeling python -m ml.train
$env:RETAINIQ_ML_VERSION = "<version printed by training>"
$bundle = "artifacts/retainiq-ml/$env:RETAINIQ_ML_VERSION"
uv run --project backend --locked --group data --group analysis --group modeling python -m ml --version $env:RETAINIQ_ML_VERSION --input "$bundle/example_input.json" --explain
uv run --project backend --locked --group data --group analysis --group modeling python -m ml --version $env:RETAINIQ_ML_VERSION --input "$bundle/example_input.json" --changes "$bundle/example_changes.json" --explain
uv run --project backend --locked --group data --group analysis --group modeling python -m retainiq.analysis.notebooks --phase 4
uv run --project backend --locked --group data --group analysis --group modeling python -m pytest backend/tests ml/tests
```

Set the local database variables from [Phase 3](learning/PHASE_03_DATA_SCIENCE.md) to include the PostgreSQL test paths. Train with `--trials` and `--folds` to bound CPU work. For verification of a previous configuration, use a new registry directory to preserve immutable runs. Inspect the reported version's JSON or notebooks instead of reusing the test set for model decisions.
