# Lecture 09 · Exploratory Data Analysis and Visualization

## Prerequisites

Know descriptive statistics, null handling and the verified data loader.

## Learning objectives

- Choose a visualization whose encoding matches the variable.
- Inspect context for a comparison.
- Explain where descriptive data analysis must stop.

## Concepts and terminology

EDA begins with row grain, variable units and missingness. Histograms describe distributions and depend on bin choice. Scatterplots help inspect joint variation, and sorted bars compare categorical rates. Always show enough denominator information to judge whether a large bar represents a small group.

Context variables change comparisons. A contract slice can have a different tenure mix and support availability. Explore within strata before interpreting pooled numbers. Use EDA findings to generate hypotheses and keep held-out scoring separate.

## Formula or engineering rule

Group rate = group numerator / group eligible denominator. The overall rate is the denominator-weighted average of group rates.

## Worked example

Illustrative group A has 4 churns among 10 and group B has 10 among 100. Group rates are 40% and 10%. The overall rate is 14/110 = 12.7%, not the simple average of 25%.

## Read the RetainIQ implementation

Open [backend/retainiq/analysis/dataset.py](../../../backend/retainiq/analysis/dataset.py#L62), lines 62–71. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def prepare_context(data):
    return data.assign(tenure_band=tenure_band(data["tenure_months"]))
```

1. Start with an independent frame for analysis context.
2. Assign analysis-friendly bands instead of mutating raw values.
3. Make model-facing categories and EDA comparison groups distinguishable.
4. Keep eligibility and missingness explicit before any chart consumes them.

The companion guide explains the adjacent workflow and its assumptions. [docs/EDA_REPORT.md](../../../docs/EDA_REPORT.md)

## Workflow

```mermaid
flowchart LR
    N0["Verify dataset"] --> N1
    N1["Describe coverage"] --> N2
    N2["Slice by context"] --> N3
    N3["Visualize"] --> N4
    N4["Check assumptions"]
```

## Common mistakes

- Plotting rates without sample sizes.
- Picking bin widths solely to make a pattern look dramatic.
- Treating a visual association as an intervention effect.

## Debugging

Inspect raw counts under the chart's actual filters. Compare categorical order, normalization and missing-value handling with the SQL definitions.

## Practice

Build a proposed contract visualization with labels that give both churn proportion and number of known labels.

### Solution and how to verify it

Aggregate churned and known counts by contract. Compute proportions with a safe denominator, sort by contract commitment or value, and add denominators as annotations or a neighboring table.

## Interview questions

**Why might subgroup and pooled plots differ?**

Different subgroup mixtures produce different weights, and composition can reverse a pooled pattern.

**Why use a histogram for charges?**

A histogram gives distribution shape, skew and coverage without implying chronological order.

## Quick revision

Never interpret a chart before understanding its row grain, denominator, units and filters.
