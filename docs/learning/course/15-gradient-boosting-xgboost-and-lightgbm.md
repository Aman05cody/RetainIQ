# Lecture 15 · Gradient Boosting, XGBoost and LightGBM

## Prerequisites

Know trees, loss functions and gradient direction.

## Learning objectives

- Explain why boosting trees are sequential.
- Contrast learning rate and tree capacity.
- Locate the CPU booster configuration.

## Concepts and terminology

Boosting adds a weak model at each stage. In gradient boosting the next learner approximates how the current predictions should change to reduce loss. Shrinkage scales this correction. More stages with a smaller learning rate can work well but cost additional training time.

XGBoost incorporates curvature and explicit penalties in split search. LightGBM uses histogram-based split search and its tree growth policy can create expressive leaves. Both were benchmark candidates in RetainIQ. Neither is deployed automatically because its implementation is more sophisticated.

## Formula or engineering rule

Additive update Fₜ(x) = Fₜ₋₁(x) + η hₜ(x), with learning rate η. For squared loss the negative gradient is y−F. Binary classification boosting commonly works on log-odds.

## Worked example

Illustrative regression prediction 4 for target 7 has residual 3. With η=0.2, adding a weak learner predicting 3 moves F to 4.6. A later stage uses the remaining error; it does not independently vote like a forest.

## Read the RetainIQ implementation

Open [ml/models.py](../../../ml/models.py#L38), lines 38–44. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
    if name == "xgboost":
        return XGBClassifier(tree_method="hist", device="cpu", eval_metric="logloss",
                             random_state=SEED, n_jobs=1, scale_pos_weight=2.5 if weighted else 1., **params)
    return LGBMClassifier(random_state=SEED, n_jobs=1, verbosity=-1, deterministic=True,
                         force_col_wise=True, scale_pos_weight=2.5 if weighted else 1., **params)


```

1. The XGBoost branch sets the tree method suitable for CPU execution.
2. It uses candidate depth, learning rate and weighting parameters.
3. The LightGBM alternative receives its own candidate limits.
4. Both enter the same comparison protocol as the linear and forest candidates.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_04_MACHINE_LEARNING.md](../../../docs/learning/PHASE_04_MACHINE_LEARNING.md)

## Workflow

```mermaid
flowchart LR
    N0["Initial prediction"] --> N1
    N1["Calculate gradients"] --> N2
    N2["Fit a shallow learner"] --> N3
    N3["Shrink update"] --> N4
    N4["Validate"]
```

## Common mistakes

- Confusing boosting with bootstrap averaging.
- Increasing trees and depth without checking validation.
- Reporting the best training trial as the selected score.

## Debugging

Inspect validation AP, variance across folds and convergence. Check the pinned model family before explaining CPU requirements.

## Practice

Compute two updates from F=0 with η=0.1 and weak predictions 2 and −1.

### Solution and how to verify it

First F=0.2; second F=0.1. For binary log-odds, probability is sigmoid(0.1)≈0.525, not 0.1.

## Interview questions

**Why use a small learning rate?**

Shrinkage reduces the impact of an individual noisy correction, often at the cost of extra trees.

**Why compare a simpler model?**

A similar validation score may favor a simpler model with lower operational cost and more stable behavior.

## Quick revision

Boosting corrects earlier errors. Capacity, learning rate and calibrated validation all matter.
