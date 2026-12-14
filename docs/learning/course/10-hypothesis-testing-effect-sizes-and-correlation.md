# Lecture 10 · Hypothesis Testing, Effect Sizes and Correlation

## Prerequisites

Know sampling uncertainty, null hypotheses and categorical counts.

## Learning objectives

- Interpret a p-value conditionally.
- Contrast significance and effect size.
- Understand Holm correction for multiple comparisons.

## Concepts and terminology

The null hypothesis is a statistical model for a comparison rather than a statement that a business effect is impossible. A p-value measures how unusual something at least as extreme is under the null and assumptions. The effect size measures magnitude. Correlation summarizes association and does not identify a causal direction.

Reviewing many hypotheses increases the chance of at least one false alarm. Holm orders p-values from smallest to largest and limits the family-wise error rate with sequential thresholds. The EDA report labels these analyses descriptive.

## Formula or engineering rule

For m ordered p-values, compare the p-value at rank i to α/(m−i+1). Stop rejection after the first comparison that fails. Adjusted p-values are bounded by 1 and monotone over ranks.

## Worked example

Illustrative p-values 0.006, 0.03 and 0.08 at α=0.05 get thresholds 0.0167, 0.025 and 0.05. Only the first clears the sequential test. An effect estimate of 0.01 could still have low operational importance.

## Read the RetainIQ implementation

Open [backend/retainiq/analysis/statistics.py](../../../backend/retainiq/analysis/statistics.py#L12), lines 12–21. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def holm(p_values):
    values = np.asarray(p_values, dtype=float)
    if values.ndim != 1 or not np.isfinite(values).all() or ((values < 0) | (values > 1)).any():
        raise ValueError("Expected a vector of finite probabilities in [0, 1].")
    order = np.argsort(values)
    adjusted = np.empty_like(values)
    adjusted[order] = np.minimum(1., np.maximum.accumulate(values[order] * np.arange(len(values), 0, -1)))
    return adjusted


```

1. Sort the tests by p-value for the sequential procedure.
2. Multiply by the remaining number of comparisons to obtain adjusted values.
3. Enforce monotonicity so later adjusted values cannot drop below earlier ones.
4. Preserve the mapping to original test labels.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_03_DATA_SCIENCE.md](../../../docs/learning/PHASE_03_DATA_SCIENCE.md)

## Workflow

```mermaid
flowchart LR
    N0["Define hypotheses"] --> N1
    N1["Choose a statistic"] --> N2
    N2["Estimate effect"] --> N3
    N3["Correct multiplicity"] --> N4
    N4["Interpret"]
```

## Common mistakes

- Reading a p-value as the probability that the null is true.
- Selecting tests after inspecting many comparisons and reporting only the smallest unadjusted values.

## Debugging

Print the contingency/table sample sizes, inspect expected frequencies, and verify the adjustment was applied to the intended hypothesis family.

## Practice

Order p-values 0.001, 0.04 and 0.049 and apply Holm at α=0.05. Explain a confident but tiny association.

### Solution and how to verify it

Reject 0.001 against 0.0167. The value 0.04 fails against 0.025, so do not reject later hypotheses. A tiny effect can reach statistical significance with a large sample and still be too small for a decision.

## Interview questions

**What is a confidence interval?**

An interval procedure has calibrated long-run coverage under its assumptions; its width reflects estimator uncertainty.

**Can a significant correlation establish a treatment effect?**

No. Confounding, reverse causation and selection can all generate an association.

## Quick revision

Report size and uncertainty together, correct families of tests, and avoid causal claims from cross-sectional evidence.
