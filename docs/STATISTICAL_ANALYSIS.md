# Statistical analysis protocol

Use the five exploratory, two-sided questions shown in the [measured analysis](EDA_REPORT.md) as one Holm family at `α = 0.05`. The report includes question, null, alternative, rationale, complete-case sample sizes, assumptions, statistic, raw and adjusted p-values, effect, and interpretation per test. The machine-readable results and reproducible code live in `data/reports/eda/analysis.json` and [statistics.py](../backend/retainiq/analysis/statistics.py).

| Method | Why it fits and what it measures |
| --- | --- |
| Pearson χ² | Compare observed categorical counts to counts expected under independence. Sum (observed − expected)² / expected. Contract, eligible support and payment cells satisfy the documented minimum expected count rule. Use Fisher exact for a sparse 2 × 2 table. |
| Cramér’s V | Square root of χ² divided by sample size × (smaller table dimension − 1). This measures magnitude without direction. An omnibus association cannot establish which pair differs. |
| Mann–Whitney U | Compare rank distributions for bounded, tied tenure. Rank-biserial effect is 2U/(n₁n₂) − 1 with churn as group 1, tying observations at half weight. Unequal distribution shapes prevent interpreting U solely as a median test. |
| Welch t | Charge mean difference divided by the square root of s₁²/n₁ + s₂²/n₂. Welch allows unequal variance. A t-based pointwise interval gives the difference in source units. |
| Support bootstrap | Resample the two observed Bernoulli groups independently using seeded binomial draws. Use the 2.5th and 97.5th percentiles for a pointwise interval for support minus no support. |
| Holm adjustment | Sort p-values. Multiply the p at each position by remaining test count and take a nondecreasing cumulative maximum capped at 1. The decision uses adjusted p-values and controls family-wise Type I error under arbitrary dependence. |

An interval describes uncertainty under assumptions, and its coverage does not repair unknown sampling or confounding. Confidence intervals shown here are pointwise. Keep effect size, outcome timing, product costs and causal evidence distinct when deciding whether to act.
