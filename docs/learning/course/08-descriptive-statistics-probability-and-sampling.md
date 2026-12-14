# Lecture 08 · Descriptive Statistics, Probability and Sampling

## Prerequisites

Know mean, ratio and random selection.

## Learning objectives

- Calculate median and sample variance.
- Differentiate empirical probabilities from repeated samples.
- Explain what a bootstrap interval means.

## Concepts and terminology

The arithmetic mean reflects every observed value. Median is a robust middle position. Variance quantifies squared deviations from the mean. A distribution describes which outcomes occur and how often. In a sample, any estimate can vary when the rows sampled change.

Bootstrapping draws observations with replacement to build a reference distribution of an estimator. It assumes the observed rows are a suitable sample for the question. Keep a train/test split intact and resample only the approved evaluation cohort when estimating uncertainty about held-out performance.

## Formula or engineering rule

Sample variance s² = Σ(xᵢ − x̄)²/(n−1). A percentile bootstrap interval uses the 2.5th and 97.5th percentiles of a chosen statistic's simulated estimates.

## Worked example

With illustrative values 2, 4 and 6, mean and median are 4. Squared deviations total 8, so sample variance is 8/2 = 4. A resample 2, 2, 6 has mean 10/3, showing how repeated draws can vary.

## Read the RetainIQ implementation

Open [ml/evaluation.py](../../../ml/evaluation.py#L48), lines 48–57. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def bootstrap(y, p, replicates=800):
    rng = np.random.default_rng(SEED)
    y, p = np.asarray(y), np.asarray(p)
    strata = [np.flatnonzero(y == label) for label in [0, 1]]
    samples = [[metrics.roc_auc_score(y[ix], p[ix]), metrics.average_precision_score(y[ix], p[ix]),
                metrics.brier_score_loss(y[ix], p[ix])]
               for _ in range(replicates)
               if (ix := np.concatenate([rng.choice(s, len(s), replace=True) for s in strata])).size]
    return {name: np.quantile(values, [.025, .975]).tolist()
            for name, values in zip(("roc_auc", "ap", "brier"), np.asarray(samples).T)}
```

1. Seed the random number generator so the simulation can be replayed.
2. Sample the same number of indices with replacement.
3. Read targets and scores together so their pairing is preserved.
4. Compute uncertainty separately for selected metrics.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_03_DATA_SCIENCE.md](../../../docs/learning/PHASE_03_DATA_SCIENCE.md)

## Workflow

```mermaid
flowchart LR
    N0["Observed sample"] --> N1
    N1["Resample row pairs"] --> N2
    N2["Compute estimator"] --> N3
    N3["Percentile interval"]
```

## Common mistakes

- Computing sample variance with the wrong denominator.
- Bootstrapping rows without considering dependent accounts.
- Interpreting an interval as certainty about the next single outcome.

## Debugging

Check that the bootstrap retains target-score pairing and document what implementation does when a resampled set lacks both classes.

## Practice

Calculate sample variance for 1, 3 and 5 and explain how an outlier of 21 changes mean and median.

### Solution and how to verify it

The initial mean is 3 and variance 4. Adding 21 gives mean 7.5 and median 4, demonstrating stronger movement in the mean. A credible interval for an estimator is different from the spread of the original observations.

## Interview questions

**Why sample with replacement?**

The empirical distribution assigns each original observation a probability; repeated selection represents drawing from that distribution.

**Why preserve paired observations?**

Breaking the mapping between scores and labels invalidates model evaluation.

## Quick revision

Separate descriptive spread, sample-to-sample variation and estimator uncertainty.
