# Lecture 03 · Churn and Customer Retention Metrics

## Prerequisites

Understand counting, Boolean labels and simple fractions.

## Learning objectives

- Calculate observed churn using the right denominator.
- Tell exposure and retention apart.
- Explain benchmark dataset limitations.

## Concepts and terminology

Churn means a customer leaves under the stated business definition. A snapshot with a Boolean outcome can describe how many observed accounts churned, but it cannot support a calendar trend or a forecasting horizon unless the data includes reliable event timing. Missing observations are unknown.

Retention is the operational effort to keep customers. The observed retained cohort is a descriptive proxy. A scenario can assume nominal contact effectiveness and cost. Historical label differences and hypothetical scenario changes cannot establish the effect of contacting a real customer.

## Formula or engineering rule

Observed churn proportion = observed churned customers / known outcome labels. Divide only when the denominator is positive.

## Worked example

The measured benchmark has 1,869 churned among 7,043 known outcomes. 1,869 ÷ 7,043 = 0.26537, or 26.54%. In an illustrative cohort of 100 rows with 20 missing outcomes and 16 observed churns, the observed proportion is 16/80 = 20%, not 16%.

## Read the RetainIQ implementation

Open [analytics/bi/business.py](../../../analytics/bi/business.py#L54), lines 54–65. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def metrics(frame):
    labeled = frame[TARGET].dropna()
    charges = frame["monthly_charges"].dropna().astype(float)
    amounts = (charges*100).round().astype("int64")
    risk = frame["risk_category"].value_counts()
    value = frame["value_tier"].value_counts()
    cumulative = frame["total_charges"].dropna().astype(float) if "total_charges" in frame else charges.iloc[:0]
    priority = frame["priority_band"].value_counts().to_dict() if "priority_band" in frame else {}
    return {
        "customers": len(frame), "label_count": len(labeled), "observed_churned": int(labeled.sum()),
        "observed_retained_proxy": int(len(labeled)-labeled.sum()), "observed_churn_proportion": ratio(labeled.sum(), len(labeled)),
        "charges_count": len(charges), "charges_total": int(amounts.sum())/100,
```

1. Drop unknown outcomes before calculating the churn denominator.
2. Use the known charge series for financial metrics rather than replacing missing charges with zero.
3. Round monthly amounts to cents of source units before summing.
4. Return independent label and charge coverage so users can inspect denominators.

The companion guide explains the adjacent workflow and its assumptions. [docs/BUSINESS_METRICS_DICTIONARY.md](../../../docs/BUSINESS_METRICS_DICTIONARY.md)

## Workflow

```mermaid
flowchart LR
    N0["Record snapshot"] --> N1
    N1["Check known labels"] --> N2
    N2["Calculate observed ratio"] --> N3
    N3["Display scope"]
```

## Common mistakes

- Counting unknowns as retained.
- Describing exposure as lifetime loss or USD.
- Assuming that two contract populations can be compared causally.

## Debugging

Filter a cohort, then print its customer count, label count and charge coverage separately. Compare rates only after those counts reconcile.

## Practice

Starting with 80 known outcomes and 16 churns, add ten rows with unknown labels and recalculate observed churn.

### Solution and how to verify it

The known count and churned count stay 80 and 16. The rate remains 20% and label coverage decreases. Adding ten retained labels would instead change the ratio to 16/90.

## Interview questions

**Can the benchmark support a monthly churn trend?**

The available source has no verified event dates for the necessary windows.

**Why show label coverage?**

A rate can change because of coverage or cohort composition. The denominator makes comparisons auditable.

## Quick revision

Population count, known outcome denominator, observed retention and future propensity are distinct.
