# Lecture 12 · Supervised Learning, Splits and Cross-Validation

## Prerequisites

Know inputs, labels, leakage and stratified sampling.

## Learning objectives

- Partition an ML experiment into fitting, tuning, calibration and final evidence.
- Explain repeated validation folds.
- Recognize the benchmark's temporal limitation.

## Concepts and terminology

Supervised learning uses features X and recorded outcomes y to fit an estimator. A model's training loss cannot be used alone as evidence of generalization. Use training folds for candidate and transformation fitting, a held-out validation portion for decisions, and a test cohort for a final evaluation. Probability calibration consumes separate validation rows when possible.

Stratification approximately preserves class proportions across partitions. A chronological split better represents a future forecasting task when genuine dates and matured labels exist. This dataset is a cross-sectional benchmark with unique customer keys and no validated horizon.

## Formula or engineering rule

For k folds, validation score mean = Σsᵢ/k. The dispersion across folds informs stability; it is not a measure of production reliability.

## Worked example

The source split has 4,225 training, 1,409 validation and 1,409 test rows. RetainIQ further divides validation into calibration and tuning. In an illustrative five-fold train split, a row belongs to one validation fold and four fitting folds.

## Read the RetainIQ implementation

Open [ml/dataset.py](../../../ml/dataset.py#L27), lines 27–33. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
    joined = rows.merge(keys, on=KEY, validate="one_to_one").sort_values(KEY).set_index(KEY)
    result = {key: group.drop(columns="split").copy()
              for key, group in joined.groupby("split")}
    validation = result.pop("validation")
    calibration, tuning = train_test_split(validation, test_size=.50, random_state=SEED,
                                            stratify=validation[TARGET])
    return {**result, "calibration": calibration, "validation": tuning}, manifest
```

1. Merge saved membership with actual rows using a one-to-one key.
2. Keep original named partitions as separate frames.
3. Split the validation population again into calibration and tuning.
4. Return the exact partition manifest to downstream training and model tracking.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_04_MACHINE_LEARNING.md](../../../docs/learning/PHASE_04_MACHINE_LEARNING.md)

## Workflow

```mermaid
flowchart LR
    N0["Verified unique rows"] --> N1
    N1["Saved stratified split"] --> N2
    N2["Cross-validated training"] --> N3
    N3["Calibration and threshold"] --> N4
    N4["Sealed test"]
```

## Common mistakes

- Selecting a threshold on the test set.
- Fitting transformers before generating the cross-validation folds.
- Calling a random benchmark split a temporal holdout.

## Debugging

Check disjoint account keys, observed class proportions and hashes. Reproduce the split from its saved membership rather than recomputing a new random seed casually.

## Practice

Trace one record in the calibration partition and list the steps where it is never used.

### Solution and how to verify it

It does not fit a candidate transformation/estimator or select a tuning configuration. It is used to fit the probability correction. The test set remains untouched until evaluation.

## Interview questions

**Why not use the exact same validation rows to fit calibration and tune thresholds?**

Independent rows reduce the tendency to select a threshold that happens to suit fitted calibrator noise.

**When would a group split replace random stratification?**

Use grouped splitting when multiple rows are related to the same account, organization or unit.

## Quick revision

Training, calibration, threshold selection and test evaluation answer different questions.
