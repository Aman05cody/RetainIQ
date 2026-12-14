# Lecture 18 · Calibration, Thresholds and Business Decisions

## Prerequisites

Know probability predictions, cross-entropy and confusion metrics.

## Learning objectives

- Explain reliability and the Brier score.
- Compare raw probabilities, Platt calibration and isotonic calibration.
- Choose thresholds with capacity constraints.

## Concepts and terminology

A calibrated probability of 0.3 should describe groups in which roughly 30% have the known outcome. Calibration can improve probability interpretation without greatly changing ranking. Platt scaling fits a smooth logistic mapping on scores. Isotonic regression fits a monotone step function with more flexibility and higher sample needs.

The alerting threshold is a business policy beyond model fitting. Too many alerts may exceed contact capacity. RetainIQ considers calibrated scores and uses a separate validation cohort to choose the decision rule, while recognizing that benchmark propensity is not a treatment response.

## Formula or engineering rule

Brier = mean((pᵢ−yᵢ)²). Observed frequency in a bin = positive labels in that bin divided by known bin observations.

## Worked example

Illustrative probabilities 0.8 and 0.3 paired with labels 1 and 0 yield Brier ((0.2)²+(0.3)²)/2=0.065. If a team can review only 20 accounts, sorting hundreds of threshold alerts still requires an explicit capacity decision.

## Read the RetainIQ implementation

Open [ml/calibration.py](../../../ml/calibration.py#L15), lines 15–23. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def fit_calibrators(y, p):
    p = clip(p)
    return {
        "raw": None,
        "sigmoid": LogisticRegression(C=10., solver="lbfgs").fit(logit(p).reshape(-1, 1), y),
        "isotonic": IsotonicRegression(out_of_bounds="clip").fit(p, y),
    }


```

1. Fit calibration only on the calibration partition, with target and raw predictions paired.
2. Clip extremes where logarithmic transformations need bounded inputs.
3. Construct the available smooth and monotonic candidate mappings.
4. Compare them on the separate validation cohort before freezing the decision.

The companion guide explains the adjacent workflow and its assumptions. [docs/THRESHOLD_OPTIMIZATION.md](../../../docs/THRESHOLD_OPTIMIZATION.md)

## Workflow

```mermaid
flowchart LR
    N0["Raw score"] --> N1
    N1["Fit independent calibration"] --> N2
    N2["Validate reliability"] --> N3
    N3["Choose review threshold"]
```

## Common mistakes

- Using the same records to fit both estimator and calibrator.
- Choosing threshold on the final holdout.
- Assuming a calibrated score transports unchanged to a shifted population.

## Debugging

Plot predicted-vs-observed bin values with bin counts. Investigate sparse bins and distinguish score drift from confirmed calibration drift.

## Practice

Compute Brier for predictions 0.4, 0.7 and outcomes 0, 1. Compare the error after moving both scores 0.1 toward their outcomes.

### Solution and how to verify it

Initial Brier=(0.16+0.09)/2=0.125. New probabilities 0.3 and 0.8 give (0.09+0.04)/2=0.065. That descriptive example does not justify post-hoc fitting on a test set.

## Interview questions

**Can perfect ranking coexist with bad calibration?**

Yes. A monotone transformation can preserve rank yet systematically overstate probabilities.

**Why separate threshold choice?**

The threshold depends on human capacity, error costs and operating goals outside probability calibration.

## Quick revision

Ranking, probability reliability and action thresholds are three different quality dimensions.
