# Lecture 11 · Feature Engineering, Class Imbalance and Leakage

## Prerequisites

Know classes, train/test separation, categories and missing values.

## Learning objectives

- Differentiate inputs available at decision time from leaked outcomes.
- Describe preprocessing for mixed columns.
- Explain why class imbalance changes evaluation.

## Concepts and terminology

Features summarize signals the model can legitimately see when scoring. Leakage occurs when a future-derived column, duplicate customer or test-driven preprocessing supplies information that real inference would not have. Treat a convenience ID as a key unless it has a defensible predictive role.

A pipeline bundles transformations with an estimator. A numeric median must be learned on training data and reused. Categorical encoding gives each declared value a machine-readable representation. Class imbalance can make accuracy high even when a model never identifies the minority class.

## Formula or engineering rule

For x with training mean μ and standard deviation σ, standardization is (x−μ)/σ. Reuse training statistics on later rows.

## Worked example

An illustrative cohort has 95 retained and 5 churned. Always predict retained and get 95% accuracy with zero churn recall. A training-only model with meaningful score ordering can be evaluated through precision–recall and capacity-aware thresholds.

## Read the RetainIQ implementation

Open [ml/preprocessing.py](../../../ml/preprocessing.py#L33), lines 33–45. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def preprocessing(linear):
    number = Pipeline([
        ("impute", SimpleImputer(strategy="median", keep_empty_features=True)),
        ("scale", StandardScaler() if linear else "passthrough"),
    ])
    category = Pipeline([
        ("impute", SimpleImputer(strategy="constant", fill_value="Missing", keep_empty_features=True)),
        ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([
        ("num", number, BASE_NUM), ("cat", category, BASE_CAT),
    ], verbose_feature_names_out=True).set_output(transform="pandas")

```

1. Define separate processing by numerical and categorical variable families.
2. Fit the imputer as part of an estimator pipeline.
3. Scale if the estimator benefits from comparable numeric units.
4. Encode categories explicitly and preserve defined unknown handling.

The companion guide explains the adjacent workflow and its assumptions. [docs/MODEL_TRAINING.md](../../../docs/MODEL_TRAINING.md)

## Workflow

```mermaid
flowchart LR
    N0["Decision-time fields"] --> N1
    N1["Validate"] --> N2
    N2["Train-fold preprocessing"] --> N3
    N3["Fit score model"] --> N4
    N4["Evaluate held out"]
```

## Common mistakes

- Using the observation label or a post-churn timestamp as a predictor.
- Fitting scaling on all rows before splitting.
- Using accuracy alone on a rare positive class.

## Debugging

Compare the model feature list with the source schema and note which fields exist before the prediction cutoff. Check that fit calls occur on training rows only.

## Practice

Design an imputation test with one train fold and one held-out extreme value. Predict the correct imputed value.

### Solution and how to verify it

If training values are 10 and 20, the imputer uses 15. A held-out value of 1000 cannot alter that fitted median. Test the transform of a missing held-out row and assert 15 before scaling.

## Interview questions

**What does data leakage look like in subscription churn?**

Using cancellation reason or account closure flags that appear only after the event leaks its outcome.

**Why keep preprocessing inside cross-validation?**

Each validation fold must see transforms learned only from that fold's training rows.

## Quick revision

Validate the feature timing, split before fitting and evaluate minority-class behavior with the right metrics.
