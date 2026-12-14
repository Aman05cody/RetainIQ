# Retention optimization

| Policy | Ranking score or ordering |
| --- | --- |
| Propensity | Benchmark propensity descending. |
| Exposure | Propensity × listed charge descending. |
| Protect | High/premium tier first, then propensity within priority groups. |
| Balanced | Mean of percentile ranks of propensity and listed charge in the filtered cohort. |
| Capacity | Exposure ordering up to the allowed number of contacts. |

Ties use the opaque reference. Filtering can incorporate segments, contracts and service attributes. The ranking engine uses each financial factor once per policy to avoid multiplying exposure by correlated charge metrics. Queue priority has no validated treatment effect.

Recommendations cite available subscription attributes, segment, tier, model contributions and propensity. A support recommendation reviews eligibility and access when an internet subscriber lacks support and that area contributes upward in the explanation. Other rules direct onboarding review, contract discussion, or manual status verification. Observed-churn labels override outreach suggestions with status verification. The engine reads no protected demographic inputs and delegates action to a human.

Budget selection assumes the same cost per contact. For each eligible customer, scenario retained value = exposure proxy × discounted contribution factor × assumed effectiveness. Net benefit subtracts the assumed fixed cost. Select positive-net customers sorted by value up to min(contact capacity, floor(budget / unit cost)). With a common cost and independent benefits, this prefix is optimal for the stated objective. Zero unit cost uses only the contact cap and leaves ROI undefined when no budget is spent. With heterogeneous costs, a discrete knapsack formulation would permit selecting a different combination. ROI = (assumption-based value − cost) / cost. The sensitivity table varies costs and effectiveness while holding other configured inputs fixed. No causal uplift, financial forecasts or automatic outreach underlie the simulated outputs.

See [value math](CUSTOMER_VALUE_INTELLIGENCE.md), the [measured example](BUSINESS_INTELLIGENCE_REPORT.md), and [implementation](../analytics/bi/business.py).
