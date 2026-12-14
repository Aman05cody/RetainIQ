# Leakage prevention and evaluation

```mermaid
flowchart LR
    A[Verified cross sectional snapshot] --> B[Full benchmark descriptive reporting]
    A --> C[Fixed stratified customer split]
    C --> D[Training only development]
    C --> E[Validation reserved]
    C --> F[Final test reserved]
    B --> G[Business investigations only]
```

- **Holdout assignment.** Sort independent source customers by key, split label-stratified at approximately 60/20/20 with seed 20261212 and persist customer memberships without labels. The split manifest records source/processed hashes, split SHA-256, and counts. This run has 4,225 training, 1,409 validation, and 1,409 test customers. A new dataset revision requires its own manifest; re-use the exact saved split for this revision.
- **Target and post-outcome leakage.** Never pass labels, IDs, post-cancellation events, or future account state to the transform. Cumulative charges are excluded because feature timing is unresolved.
- **Temporal leakage.** Imported timestamps are operational metadata. They do not establish a feature cutoff or target horizon. For production use dated observations and matured labels with chronological windows and horizon gaps. Group repeated customer records as required by the estimand.
- **Preprocessing leakage.** Operational cleaning is deterministic. Fit imputation, encoding, scaling, feature selection and resampling only within training folds. Fit any calibration with a distinct calibration window when applicable.
- **Duplicate leakage.** Phase 2 eliminates conflicting/duplicate records. Split requires unique customer keys and tests disjoint membership.
- **Selection leakage.** Reserve validation for predefined development decisions and test for one final assessment. Full-data insights, significance tests and profile rankings are for descriptive business reporting. They cannot determine a model feature, threshold, algorithm or hyperparameter. Notebook 07 inspects only unsupervised coverage of predetermined training features. Because the benchmark is public and full-data aggregate patterns are visible, keep future process separation explicit and use a new untouched cohort for production confirmation.

Paths under `data/processed/eda/` are local, Git-ignored artifacts. Verify split integrity before reuse. See [candidate transforms](FEATURE_ENGINEERING.md) and [statistical methods](STATISTICAL_ANALYSIS.md).
