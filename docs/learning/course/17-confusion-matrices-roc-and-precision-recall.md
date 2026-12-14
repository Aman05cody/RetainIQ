# Lecture 17 · Confusion Matrices, ROC and Precision–Recall

## Prerequisites

Know binary labels, thresholds and the difference between scores and classes.

## Learning objectives

- Read all four confusion-matrix cells.
- Calculate precision, recall and F1.
- Interpret ROC AUC and average precision.

## Concepts and terminology

A threshold converts a score into a class. True positives are selected actual positives; false positives are selected actual negatives. Recall asks how many positives were found. Precision asks how often an alert was correct. The threshold determines both.

ROC AUC summarizes ranking across positive and negative examples. A precision–recall curve helps evaluate positive classes with imbalance. Average precision summarizes that curve with recall-weighted precision steps. RetainIQ reports all relevant metrics on the same frozen holdout.

## Formula or engineering rule

Precision=TP/(TP+FP), recall=TP/(TP+FN), and F1=2PR/(P+R). False positive rate=FP/(FP+TN).

## Worked example

Illustrative TP=18, FP=12, FN=2, TN=68. Precision is 0.60; recall is 0.90; F1 is 0.72 and false positive rate is 0.15. The actual frozen benchmark ROC AUC is about 0.8522 and AP about 0.6619.

## Read the RetainIQ implementation

Open [ml/evaluation.py](../../../ml/evaluation.py#L9), lines 9–25. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def score(y, p, threshold=.5):
    y, p = np.asarray(y, dtype=int), np.asarray(p, dtype=float)
    predicted = p >= threshold
    tn, fp, fn, tp = metrics.confusion_matrix(y, predicted, labels=[0, 1]).ravel()
    precision, recall, _ = metrics.precision_recall_curve(y, p)
    return {
        "accuracy": float(metrics.accuracy_score(y, predicted)),
        "balanced_accuracy": float(metrics.balanced_accuracy_score(y, predicted)),
        "precision": float(metrics.precision_score(y, predicted, zero_division=0)),
        "recall": float(metrics.recall_score(y, predicted, zero_division=0)),
        "f1": float(metrics.f1_score(y, predicted, zero_division=0)),
        "f2": float(metrics.fbeta_score(y, predicted, beta=2, zero_division=0)),
        "specificity": float(tn / (tn + fp)),
        "roc_auc": float(metrics.roc_auc_score(y, p)),
        "ap": float(metrics.average_precision_score(y, p)),
        "pr_auc": float(metrics.auc(recall, precision)),
        "mcc": float(metrics.matthews_corrcoef(y, predicted)),
```

1. Select predicted classes at the supplied decision threshold.
2. Unpack the confusion matrix in its declared label order.
3. Compute threshold-dependent metrics from decisions.
4. Compute ranking and probability scores from the original probabilities.

The companion guide explains the adjacent workflow and its assumptions. [docs/MODEL_TRAINING.md](../../../docs/MODEL_TRAINING.md)

## Workflow

```mermaid
flowchart LR
    N0["Scores and true outcomes"] --> N1
    N1["Apply threshold"] --> N2
    N2["Confusion cells"] --> N3
    N3["Ranking and probability metrics"]
```

## Common mistakes

- Mixing metrics from different cohorts or thresholds.
- Equating ROC AUC with percent correct.
- Comparing AP without noting positive prevalence.

## Debugging

Print the confusion matrix with named cells and verify that all four counts sum to labeled observations. Test positive-label direction using a perfect illustrative ranking.

## Practice

If a tighter threshold reduces predicted positives to 20, with 15 true positives, calculate precision and recall if there are still 20 actual positives.

### Solution and how to verify it

Precision=15/20=0.75 and recall=15/20=0.75. This threshold misses five positive accounts while producing five false alerts.

## Interview questions

**Why might PR be more useful than ROC for rare churn?**

Precision focuses on how many selected alerts are genuinely positive. That is operationally valuable when false alerts can dominate.

**Does accuracy measure calibration?**

No. Accuracy ignores the probability magnitude beyond class selection.

## Quick revision

Use confusion metrics for one threshold and ranking metrics for score ordering. State the validation cohort every time.
