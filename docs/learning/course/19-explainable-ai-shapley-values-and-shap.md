# Lecture 19 · Explainable AI, Shapley Values and SHAP

## Prerequisites

Know marginal contribution, expected value and log-odds.

## Learning objectives

- Explain a local explanation and its reference value.
- Calculate Shapley contributions in a two-feature example.
- Identify interpretation limits.

## Concepts and terminology

Shapley values allocate the prediction difference from a baseline among features by averaging a feature's marginal contribution across feature coalitions. SHAP methods approximate or efficiently compute that idea for particular models and assumptions. The background distribution and feature dependencies affect how attribution is distributed.

RetainIQ groups transformed contributions back to understandable feature names and presents a signed waterfall. The raw explainer output may be log-odds, whereas the UI's calibrated probability can be a separate value. A positive feature contribution does not show what changing the feature would do to a real person.

## Formula or engineering rule

For two features, contribution of A is half of [f(A)−f(empty)] plus half of [f(A,B)−f(B)]. Sum of the contributions reconstructs f(A,B)−f(empty) on the reported output scale.

## Worked example

Illustrative scores f(empty)=0.2, f(A)=0.5, f(B)=0.4, f(A,B)=0.9. A contributes 0.40 and B 0.30. Baseline 0.2 plus 0.70 reconstructs 0.9. In a log-odds scale this arithmetic stays on log-odds.

## Read the RetainIQ implementation

Open [ml/explain.py](../../../ml/explain.py#L52), lines 52–65. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
    def summarize(self, frame, top=4):
        values, residual = self.grouped(frame)
        result = []
        for i, row in enumerate(values.values):
            contributions = sorted(zip(values.feature_names, row), key=lambda pair: -abs(pair[1]))
            up = [{"feature": name, "value": float(value)} for name, value in contributions if value > 0][:top]
            down = [{"feature": name, "value": float(value)} for name, value in contributions if value < 0][:top]
            result.append({
                "scale": self.scale, "baseline": float(values.base_values[i]),
                "raw_output": float(values.base_values[i] + row.sum()),
                "positive": up, "negative": down,
                "all_contributions": {name: float(value) for name, value in contributions},
                "max_batch_additivity_residual": residual,
                "summary": "Largest upward contribution: " + (up[0]["feature"] if up else "none")
```

1. Compute attribution for the current model and transformed row batch.
2. Aggregate compatible transformed columns into business groups.
3. Check reconstruction against the raw output.
4. Expose labels and scale so the frontend can present local evidence accurately.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_04_MACHINE_LEARNING.md](../../../docs/learning/PHASE_04_MACHINE_LEARNING.md)

## Workflow

```mermaid
flowchart LR
    N0["Feature input"] --> N1
    N1["Model transformation"] --> N2
    N2["SHAP attributions"] --> N3
    N3["Group and check additivity"] --> N4
    N4["Customer 360"]
```

## Common mistakes

- Adding probability percentage points to log-odds contributions.
- Treating correlated predictors as a unique causal explanation.
- Confusing global mean magnitude with one customer's sign.

## Debugging

Compare the base value plus contributions with the raw model score. If reconstruction fails, inspect preprocessing column order and output scale before the visualization.

## Practice

For the example above, recompute B and explain what happens if A and B are nearly redundant signals in the data.

### Solution and how to verify it

B averages (0.4−0.2) and (0.9−0.5), yielding 0.30. Redundant predictors can share credit differently depending on the background assumptions; the sum may still reconstruct the prediction.

## Interview questions

**What is a SHAP baseline?**

The reference model output under the explainer's background distribution.

**Does a positive SHAP value justify a price intervention?**

No. It describes contribution to a model output under stated assumptions, not an identified treatment effect.

## Quick revision

Check reference, scale, grouping and additivity before interpretation.
