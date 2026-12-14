# Lecture 16 · Hyperparameter Search and Model Selection

## Prerequisites

Know cross-validation and the candidate model families.

## Learning objectives

- Distinguish parameters from hyperparameters.
- Compare configurations with a reproducible selection rule.
- Explain why audit evidence includes runner-up candidates.

## Concepts and terminology

Fitted parameters, such as weights, depend on fitting observations. Hyperparameters set model structure or training procedure, such as maximum depth or regularization. Search tries candidate combinations and evaluates each through the same folds. More trials cost time and can overfit a validation protocol.

RetainIQ filters candidates using a baseline, AP comparisons and Brier score, then resolves near ties with complexity and operational evidence. Freeze the decision and logging before reading the final held-out report.

## Formula or engineering rule

Compute fold AP mean and standard deviation, compare validation AP to the baseline, and inspect Brier as a tie-breaker for calibrated scores.

## Worked example

Illustrative candidates A and B have validation AP 0.65 and 0.651 and Brier 0.14 and 0.139. A faster, simpler A may be a defensible selection if both are within the configured guardrails. A candidate below the prevalence baseline is not viable here.

## Read the RetainIQ implementation

Open [ml/train.py](../../../ml/train.py#L47), lines 47–62. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def selection(rows):
    viable = [name for name in FAMILIES[1:] if rows[name]["validation"]["ap"] > rows["dummy"]["validation"]["ap"]]
    if not viable:
        raise ValueError("No evaluated model beats the prevalence baseline.")
    best_cv = max(rows[n]["search"]["best"]["ap_mean"] for n in viable)
    best_ap = max(rows[n]["validation"]["ap"] for n in viable)
    shortlist = [n for n in viable if rows[n]["search"]["best"]["ap_mean"] >= best_cv-.025
                 and rows[n]["validation"]["ap"] >= best_ap-.008]
    if not shortlist:
        shortlist = [max(viable, key=lambda name: rows[name]["validation"]["ap"])]
    best_brier = min(rows[n]["validation"]["brier"] for n in shortlist)
    viable = [n for n in shortlist if rows[n]["validation"]["brier"] <= best_brier+.005]
    ranks = {"logistic": 0, "forest": 1, "xgboost": 2, "lightgbm": 2}
    winner = min(viable, key=lambda n: (ranks[n], rows[n]["search"]["best"]["ap_std"], rows[n]["milliseconds_per_256"]))
    return winner, {"shortlist": shortlist, "competitive": viable,
                    "rationale": "Require AP above dummy, shortlist within .008 validation and .025 CV AP; "
```

1. Reject models that do not beat the dummy candidate on validation AP.
2. Compare cross-validation and validation metrics together rather than choosing from a single number.
3. Narrow the shortlist with a Brier tolerance.
4. Prefer lower operational complexity and stable, faster candidates when evidence is close.

The companion guide explains the adjacent workflow and its assumptions. [docs/MODEL_TRAINING.md](../../../docs/MODEL_TRAINING.md)

## Workflow

```mermaid
flowchart LR
    N0["Choose fold protocol"] --> N1
    N1["Search configurations"] --> N2
    N2["Compare candidate metrics"] --> N3
    N3["Freeze winner"] --> N4
    N4["Evaluate once"]
```

## Common mistakes

- Tuning until the held-out report looks attractive.
- Comparing scores computed on different folds.
- Optimizing latency without keeping prediction quality constraints explicit.

## Debugging

Compare seed, feature grouping, validation class proportions and configuration recorded in MLflow. Confirm a run used the same split checksum before interpreting different scores.

## Practice

Draft a two-candidate selection memo addressing validation AP, Brier, latency, and the held-out access rule.

### Solution and how to verify it

Name the shared split and predeclared tolerances. Report each measurement, justify any preference for simpler operations, and freeze the chosen configuration before revealing held-out performance.

## Interview questions

**How can hyperparameter search overfit?**

Repeatedly choosing using a finite validation sample can exploit its noise.

**Why record configuration and code hashes?**

Model lineage makes results reproducible and reveals when comparisons use different inputs or implementations.

## Quick revision

Search is a controlled comparison. Domain utility and operational complexity matter near a statistical tie.
