# Lecture 23 · Retention Prioritization, What-If and Optimization

## Prerequisites

Know ranks, unit costs and descriptive model exposure.

## Learning objectives

- Translate a budget and capacity into feasible contact counts.
- Explain the fixed-cost selection algorithm.
- Separate model sensitivity and real treatment effects.

## Concepts and terminology

An optimizer chooses a set of eligible accounts. Each candidate has a modeled benefit based on charge, propensity, survival, margin, discount and assumed effectiveness. With one fixed contact cost, selecting the largest positive estimated gains up to both limits solves the modeled count-constrained problem. Variable costs yield a different problem such as knapsack.

A what-if score changes the model input for one hypothetical record and compares before with after. It shows model sensitivity around that record. An action's causal effect would require verified outcomes and an intervention design.

## Formula or engineering rule

Maximum contacts = min(capacity, floor(budget/cost)) for cost > 0. Net modeled benefit = estimated retained value − spent; ROI = net modeled benefit/spent when spent is positive.

## Worked example

Illustrative budget 80, capacity 5 and contact cost 12 allow at most five contacts and spend 60. If the five benefits total 95, net benefit is 35 and ROI is 35/60 = 58.3%. The assumption inputs determine the amount.

## Read the RetainIQ implementation

Open [analytics/bi/business.py](../../../analytics/bi/business.py#L138), lines 138–152. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def budget_plan(frame, settings=Scenario(), filters=Filters()):
    cohort = select(frame, filters)
    if settings.retained_proxy_only:
        cohort = cohort.loc[cohort[TARGET].eq(False).fillna(False)]
    cohort = cohort.loc[cohort["propensity"].ge(settings.min_propensity) & cohort["exposure_proxy"].notna()].copy()
    cohort["scenario_retained_value"] = cohort["exposure_proxy"] * scenario_factor(settings) * settings.effectiveness
    choices = cohort.loc[cohort["scenario_retained_value"].gt(settings.cost)].sort_values(
        ["scenario_retained_value", "customer_ref"], ascending=[False, True])
    budget, price = Decimal(str(settings.budget)), Decimal(str(settings.cost))
    affordable = int(budget//price) if price else settings.capacity
    chosen = choices.head(min(settings.capacity, affordable))
    spent = float(price*len(chosen))
    benefit = float(chosen["scenario_retained_value"].sum())
    return {
        "scope": "assumption_only_constant_cost_scenario", "assumptions": asdict(settings), "filters": asdict(filters),
```

1. Build the active filtered cohort and apply eligibility constraints.
2. Use the scenario factor and effectiveness to estimate per-candidate benefit.
3. Compare benefit with cost and sort candidates consistently.
4. Bound chosen contacts by both team capacity and affordable count.

The companion guide explains the adjacent workflow and its assumptions. [docs/RETENTION_OPTIMIZATION.md](../../../docs/RETENTION_OPTIMIZATION.md)

## Workflow

```mermaid
flowchart LR
    N0["Scoped accounts"] --> N1
    N1["Eligible candidates"] --> N2
    N2["Model gains"] --> N3
    N3["Enforce spending limits"] --> N4
    N4["Human review"]
```

## Common mistakes

- Calling hypothetical propensity changes confirmed retention effects.
- Summing ROI values across alternative scenarios.
- Applying the greedy fixed-cost rule when costs differ.

## Debugging

Record the exact budget, capacity, per-contact amount, effect, margin and filters. Check zero-cost and zero-capacity inputs separately.

## Practice

At budget 40, capacity 5, cost 12, and model benefits 31, 26, 21, 13, 10, choose contacts and calculate net benefit.

### Solution and how to verify it

Three fit the budget. Choose 31, 26, 21. Spend 36 and estimate net benefit 78−36=42. The benefit of 10 does not cover cost; the 13 remains feasible only if capacity and budget increase.

## Interview questions

**Why is fixed-cost optimization greedy here?**

Each selected contact consumes the same resource, so including a lower-benefit contact while excluding a higher one cannot improve the objective.

**What would verify actual effectiveness?**

A prospective design that accounts for confounding, typically randomized or otherwise carefully validated.

## Quick revision

Keep validity, resource use, expected benefit and actual causality distinct.
