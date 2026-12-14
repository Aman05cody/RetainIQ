# RetainIQ IBM Telco benchmark analysis

## Executive summary

The sample contains 7,043 customers and 21 publisher fields. Observed churn is 26.54% (1,869 labels). The sum of listed monthly charges is 456,116.60 source units.

## Dataset and quality

Source SHA-256 `16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91`. The cleaned data has 0 duplicate keys and 0 inconsistent service combinations. Total charges are missing for 11 customers, including 11 at zero tenure. See JSON for distributions and diagnostic flags.

## Customer behaviour

| Contract | Customers | Observed churn |
| --- | ---: | ---: |
| Month-to-month | 3,875 | 42.71% |
| One year | 1,473 | 11.27% |
| Two year | 1,695 | 2.83% |

| Profile with ≥100 customers | Customers | Observed churn |
| --- | ---: | ---: |
| Month-to-month, 0–11 months, Fiber optic internet | 876 | 70.55% |
| Month-to-month, 12–23 months, Fiber optic internet | 431 | 51.74% |
| Month-to-month, 24–47 months, Fiber optic internet | 544 | 44.30% |
| Month-to-month, 0–11 months, DSL internet | 660 | 43.33% |
| Month-to-month, 48+ months, Fiber optic internet | 277 | 28.88% |

## Hypothesis tests

Five two-sided exploratory hypotheses form one Holm-adjusted family at α = 0.05. Intervals are pointwise.

| Question | Method | Statistic | Raw p | Holm p | Effect |
| --- | --- | ---: | ---: | ---: | --- |
| Does contract type have different observed churn proportions? | Pearson χ² | 1184.597 | 5.86e-258 | 2.93e-257 | 0.4101 Cramér’s V |
| Do tenure distributions differ by outcome? | Mann–Whitney U | 2515538.000 | 2.42e-208 | 9.68e-208 | -0.4797 rank-biserial r (churn minus retained) |
| Does mean monthly charge differ by outcome? | Welch t | 18.408 | 8.59e-73 | 8.59e-73 | 13.1762 mean difference (churn minus retained) |
| Is technical support associated with churn among internet subscribers? | Pearson χ² | 415.471 | 2.36e-92 | 4.72e-92 | 0.2744 Cramér’s V |
| Do payment categories differ in observed churn? | Pearson χ² | 648.142 | 3.68e-140 | 1.1e-139 | 0.3034 Cramér’s V |

### Contract

Does contract type have different observed churn proportions? H₀ — The outcome and contract are independent. H₁ — At least one contract proportion differs.
Categorical contract and binary outcome call for a contingency-table test. Independent customers and adequate expected counts. Reject H₀ at the family-adjusted threshold. Review contract and tenure jointly before advancing an offer hypothesis. The benchmark cannot establish timing or causation.
Complete-case n = 7,043.
Smallest expected cell count = 390.89.

### Tenure

Do tenure distributions differ by outcome? H₀ — The two tenure distributions are identical. H₁ — The distributions differ.
Bounded, tied tenure values make a rank-based contrast useful. Independent observations and tie-adjusted ranks; a median interpretation needs similar shapes. Reject H₀ at the family-adjusted threshold. Review onboarding and later lifecycle experiences separately. The benchmark cannot establish timing or causation.
Complete-case n = 7,043.
Median tenure was 10 versus 38 months for churn and retained proxy.

### Charges

Does mean monthly charge differ by outcome? H₀ — The two population means are equal. H₁ — The means differ.
The business estimand is a difference in average charges, with unequal variance allowed. Independent observations, finite variance, large groups; Welch allows unequal variances. Reject H₀ at the family-adjusted threshold. Investigate bundle mix and price changes with dated billing data. The benchmark cannot establish timing or causation.
Complete-case n = 7,043.
Pointwise 95% interval for mean difference [11.77, 14.58].

### Support

Is technical support associated with churn among internet subscribers? H₀ — Support and outcome are independent. H₁ — The proportions differ.
Both variables are binary within the eligible internet customer population. Independent observations and adequate counts; excludes customers without internet. Reject H₀ at the family-adjusted threshold. Investigate access to support and differences in plan mix before designing a trial. The benchmark cannot establish timing or causation.
Complete-case n = 5,517.
Smallest expected cell count = 650.58.
Support minus no support was -26.47 percentage points. The pointwise bootstrap 95% interval was [-28.69, -24.21] points.

### Payment

Do payment categories differ in observed churn? H₀ — Payment method and outcome are independent. H₁ — At least one payment proportion differs.
The categorical payment method has multiple levels and the outcome is binary. Independent customers and adequate expected counts. Reject H₀ at the family-adjusted threshold. Check billing failures and tenure by payment method using dated events. The benchmark cannot establish timing or causation.
Complete-case n = 7,043.
Smallest expected cell count = 403.89.

## Financial analysis

Mean monthly charge was 64.76 and median 70.35. The highest-charge 1,409 customers account for 31.86% of the sum. Customers labeled churned account for 139,130.85 charge units (30.50%).

| Contract | Charges | Average | Churn-associated charges |
| --- | ---: | ---: | ---: |
| Month-to-month | 257,294.15 | 66.40 | 120,847.10 |
| One year | 95,816.60 | 65.05 | 14,118.45 |
| Two year | 103,005.85 | 60.77 | 4,165.30 |

## Feature engineering and Phase 4

Predefined candidates were profiled on 4,225 training customers. Keep the persisted test partition isolated and fit any learned transforms inside training folds.

## Business opportunities

- **Observed churn across contract groups**. Examine onboarding and contract choices jointly before defining an intervention.
- **Technical support adoption and observed churn**. Investigate eligibility, plan mix and support access before considering a controlled trial.
- **Recorded charges are concentrated among higher-charge customers**. Reconcile bundle composition and billing units before making an exposure claim.

## Limitations and reconciliation

This benchmark has unverified representativeness, absent record-level dates and no currency code. Recorded charges cannot establish MRR, realized losses, CLV or forward exposure. The feature cutoff and a forward churn horizon require authorized temporal data.

PostgreSQL/Pandas reconciliation status — **matched**.

Full-benchmark descriptive evidence is for business reporting. Model development uses the training lane only.
