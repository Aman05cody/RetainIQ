# Operating thresholds and risk bands

Sweep each distinct decision-validation score plus 0 and 1. Classify score ≥ threshold. The same score always receives the same decision, which avoids splitting score ties at a capacity boundary. Output precision, recall, F1, F2, false-positive and false-negative proportions, and number and share flagged.

| Mode | Objective on decision validation |
| --- | --- |
| Balanced | Maximize F1, then precision, then the higher threshold. Default. |
| Recall | Maximize F2 with precision ≥ 0.35. |
| Precision | Maximize precision with recall ≥ 0.25. |
| Capacity | Maximize recall subject to the configured fraction of validation rows flagged. Default capacity 20%. |
| Cost | Minimize the hypothetical cost defined below. |

Cost = contact cost × (TP+FP) + missed value × [FN + (1 − effectiveness) × TP]. Defaults are one hypothetical unit per outreach, ten per eligible missed outcome, and 20% assumed effectiveness. These are configurable planning inputs. No measured intervention, revenue, or uplift underlies them. Held-out metrics never tune the threshold.

Operational bands are the validation score median, 80th percentile and 95th percentile, frozen separately from the classification threshold. Interpret low, moderate, high and critical as benchmark queue labels. Tied quantiles can collapse a band. The [evaluation report](MODEL_EVALUATION.md) records the actual policy.
