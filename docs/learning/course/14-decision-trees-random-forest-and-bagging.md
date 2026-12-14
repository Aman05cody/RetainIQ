# Lecture 14 · Decision Trees, Random Forest and Bagging

## Prerequisites

Understand classification, rates and the train/validation boundary.

## Learning objectives

- Calculate impurity and information gain.
- Explain recursive partitioning.
- Distinguish the bootstrap sample from feature subsampling.

## Concepts and terminology

A tree chooses a split that makes children more homogeneous according to an impurity metric. It recurses until a stopping condition, then estimates a leaf distribution from training labels. Deep leaves can memorize small training cohorts.

A random forest trains several decorrelated trees, typically using bootstrap rows and a random subset of candidate features at each split. Averaging makes the prediction less sensitive to any single high-variance tree. The supervised benchmark evaluates the forest alongside simpler and boosted candidates.

## Formula or engineering rule

Binary Gini = 1−p²−(1−p)². Entropy = −Σ pₖ log₂ pₖ. Split gain is parent impurity minus the size-weighted child impurity.

## Worked example

Illustrative parent has 4 churned and 4 retained, so Gini is 0.5. One split creates two groups of four, with label mixes 3:1 and 1:3. Each Gini is 0.375, giving weighted gain 0.125.

## Read the RetainIQ implementation

Open [ml/models.py](../../../ml/models.py#L36), lines 36–43. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
    if name == "forest":
        return RandomForestClassifier(random_state=SEED, n_jobs=1, class_weight=weight, **params)
    if name == "xgboost":
        return XGBClassifier(tree_method="hist", device="cpu", eval_metric="logloss",
                             random_state=SEED, n_jobs=1, scale_pos_weight=2.5 if weighted else 1., **params)
    return LGBMClassifier(random_state=SEED, n_jobs=1, verbosity=-1, deterministic=True,
                         force_col_wise=True, scale_pos_weight=2.5 if weighted else 1., **params)

```

1. The branch instantiates the random forest candidate.
2. Hyperparameters control the tree depth, leaf size or number of trees through the supplied configuration.
3. The shared seed bounds nondeterminism in experiments.
4. Other branches implement separate model families under the same classifier interface.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_04_MACHINE_LEARNING.md](../../../docs/learning/PHASE_04_MACHINE_LEARNING.md)

## Workflow

```mermaid
flowchart LR
    N0["Bootstrap rows"] --> N1
    N1["Fit diverse trees"] --> N2
    N2["Average probabilities"] --> N3
    N3["Validate trade-offs"]
```

## Common mistakes

- Interpreting a branch as a causal rule.
- Growing trees without controlling depth or leaf size.
- Assuming forests always outperform a simpler model.

## Debugging

Compare training/validation scores and look for small terminal leaves. Inspect model family and repeated-fold scores in the frozen report.

## Practice

Compute impurity gain for an illustrative split placing all four positives in one leaf and all negatives in the other.

### Solution and how to verify it

Both child impurities are zero, leaving gain 0.5. A perfect training gain can still generalize poorly if it came from a leaked feature or tiny sample.

## Interview questions

**What differs between bagging and a forest?**

Bagging averages models trained on bootstrap samples; forests also randomize the set of features offered at splits.

**Why do trees overfit?**

Repeated data-driven splits can partition noise until leaves have little reliable evidence.

## Quick revision

Tree splitting maximizes training purity. Random forests lower sensitivity through diverse fitted trees.
