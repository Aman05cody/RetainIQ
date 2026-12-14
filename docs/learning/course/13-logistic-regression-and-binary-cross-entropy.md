# Lecture 13 · Logistic Regression and Binary Cross-Entropy

## Prerequisites

Know vectors, natural logarithms and train-fold feature scaling.

## Learning objectives

- Turn a linear score into a probability.
- Calculate binary cross-entropy for one observation.
- Explain gradient descent and regularization.

## Concepts and terminology

Logistic regression learns a linear log-odds score z = w·x+b. The sigmoid transforms it to a value between zero and one. Positive coefficients increase log-odds when other encoded inputs are held fixed. Coefficients are associations on the training design.

Binary cross-entropy penalizes confidence in the wrong outcome. Gradient descent updates a parameter against the loss gradient. Regularization penalizes large weights and can reduce overfitting. L1 favors sparse coefficients and L2 shrinks large magnitudes smoothly. RetainIQ uses library estimators rather than hand-writing its optimizer.

## Formula or engineering rule

σ(z)=1/(1+e^(−z)). Loss = −[y ln(p)+(1−y)ln(1−p)]. For one data row the unregularized gradient for wⱼ is (p−y)xⱼ.

## Worked example

Illustrative z=0 gives p=0.5 and loss ln 2≈0.693 for either class. At p=0.8 with label 1 the loss is −ln(0.8)≈0.223. If xⱼ=2, its gradient is (0.8−1)×2=−0.4, so a learning step of 0.1 increases wⱼ by 0.04.

## Read the RetainIQ implementation

Open [ml/models.py](../../../ml/models.py#L29), lines 29–42. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def estimator(name, params, weighted):
    if name == "dummy":
        return DummyClassifier(strategy="prior")
    weight = "balanced" if weighted else None
    if name == "logistic":
        return LogisticRegression(solver="saga", random_state=SEED, max_iter=4000, tol=.001,
                                  penalty="elasticnet", class_weight=weight, **params)
    if name == "forest":
        return RandomForestClassifier(random_state=SEED, n_jobs=1, class_weight=weight, **params)
    if name == "xgboost":
        return XGBClassifier(tree_method="hist", device="cpu", eval_metric="logloss",
                             random_state=SEED, n_jobs=1, scale_pos_weight=2.5 if weighted else 1., **params)
    return LGBMClassifier(random_state=SEED, n_jobs=1, verbosity=-1, deterministic=True,
                         force_col_wise=True, scale_pos_weight=2.5 if weighted else 1., **params)
```

1. The estimator factory chooses a family explicitly.
2. Logistic regression receives its candidate regularization values and class-weight policy.
3. Parallel candidate families share the surrounding preprocessing and evaluation contract.
4. Native solver details are delegated to the pinned library.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_04_MACHINE_LEARNING.md](../../../docs/learning/PHASE_04_MACHINE_LEARNING.md)

## Workflow

```mermaid
flowchart LR
    N0["Encoded inputs"] --> N1
    N1["Linear score"] --> N2
    N2["Sigmoid probability"] --> N3
    N3["Loss and gradient"] --> N4
    N4["Penalized update"]
```

## Common mistakes

- Using the model's probability as an automatic action.
- Comparing raw coefficients across incompatible input scales.
- Applying log to exactly zero in a handwritten loss.

## Debugging

Inspect the fitted transformed column order and scaling. Check probability range, polarity of the positive class and regularization parameters before interpreting coefficients.

## Practice

Implement a two-parameter logistic prediction and one gradient update using Python math. Compare predicted probability before and after a positive example update.

### Solution and how to verify it

Start with w=b=0 and x=2, label 1. For step 0.1, w becomes 0.1 and b becomes 0.05. The next z is 0.25 and sigmoid is about 0.562.

## Interview questions

**How does cross-entropy differ from accuracy?**

Cross-entropy penalizes probability quality at all thresholds. Accuracy depends on the chosen threshold.

**Why regularize?**

A penalty trades some fitting flexibility for better stability and generalization.

## Quick revision

Logistic regression is a probability classifier with linear log-odds, not a single unbounded regression output.
