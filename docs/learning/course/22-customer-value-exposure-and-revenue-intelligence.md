# Lecture 22 · Customer Value, Exposure and Revenue Intelligence

## Prerequisites

Know percentiles, observed vs predicted values and calibrated propensity.

## Learning objectives

- Explain value tiers and charge coverage.
- Calculate a propensity-weighted exposure proxy.
- Reconcile a segment contribution with the total.

## Concepts and terminology

Value tiers organize customers by observed charge cut points. They are descriptive boundaries and can change when an approved reference changes. Record missing charges separately. The exposure proxy multiplies a present listed monthly charge by a present benchmark propensity. It does not infer future invoice loss, treatment response or a currency.

RetainIQ sums the customer-level products. Do not multiply group average propensity by group sum of charges unless the covariance assumption is defensible. Both high-value and high-risk customers may be prioritized, but eligibility and review capacity remain separate constraints.

## Formula or engineering rule

E = Σᵢ pᵢ cᵢ over customers with both fields present. Segment contribution equals segment exposure divided by scoped total exposure if nonzero.

## Worked example

Illustrative two customers have (p,c)=(0.8,100) and (0.2,20). Exposure is 80+4=84, whereas mean propensity 0.5 × total charge 120 gives 60. On the actual benchmark the verified exposure proxy is about 141,203.0312 source units.

## Read the RetainIQ implementation

Open [analytics/bi/business.py](../../../analytics/bi/business.py#L42), lines 42–49. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def exposure(propensity, charge):
    if not isfinite(propensity) or not 0 <= propensity <= 1:
        raise ValueError("Benchmark propensity must be in [0, 1].")
    if charge is not None and (not isfinite(charge) or charge < 0):
        raise ValueError("Recorded charges must be finite and nonnegative when known.")
    return None if charge is None else float(propensity*charge)


```

1. Accept propensity and the observed charge as separate business inputs.
2. Validate their numerical meaning before multiplying.
3. Keep unknown input handling separate from a legitimate zero charge.
4. Aggregate only eligible products at the group or executive layer.

The companion guide explains the adjacent workflow and its assumptions. [docs/CUSTOMER_VALUE_INTELLIGENCE.md](../../../docs/CUSTOMER_VALUE_INTELLIGENCE.md)

## Workflow

```mermaid
flowchart LR
    N0["Required source columns"] --> N1
    N1["Validate coverage"] --> N2
    N2["Customer product"] --> N3
    N3["Segment totals"] --> N4
    N4["Reconciliation"]
```

## Common mistakes

- Displaying currency symbols with no currency evidence.
- Averaging already aggregated segment ratios without weights.
- Multiplying independent group means as if risks and charges were unrelated.

## Debugging

Take a single cohort, compute the per-row products and inspect the sum before rounding. Compare segment sum with total and look for unknown groups.

## Practice

If two segments have exposure 84 and 21, find each percentage contribution. Explain what a missing third segment requires.

### Solution and how to verify it

The total is 105 and contributions are 80% and 20%. If a third segment has missing exposures, record its coverage honestly rather than presuming zero risk.

## Interview questions

**Why show coverage alongside exposure?**

Proxy totals only reflect matched charge and score rows.

**What does a higher value tier imply?**

It means the recorded amount clears reference cut points. It does not guarantee profit or retention responsiveness.

## Quick revision

Numeric exposure is a descriptive prioritization proxy in source units, supported only where both input values exist.
