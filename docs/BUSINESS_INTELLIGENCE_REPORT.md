# RetainIQ benchmark business intelligence

Frozen model `4fd18808f1e672d0` · segmentation `e598080f5b3b8fa7`.

The verified benchmark contains 7,043 records. Observed churn proportion is 26.54%. Listed monthly charges total 456,116.60 source units. The propensity-weighted exposure proxy is **141,203.03** source units.
The source has unknown currency, time horizon and representativeness. Descriptive scoring covers the full benchmark, including model-development rows. This report cannot establish monthly losses, MRR, treatment effect or CLV.

## Segment profiles

| Segment | Customers | Median tenure | Mean monthly charges | Observed churn | Mean propensity | Exposure proxy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| S01 Lower-charge · no internet | 3,429 | 12 | 40.81 | 27.00% | 26.90% | 52,766.27 |
| S02 Higher-charge · Fiber optic | 3,614 | 46 | 87.48 | 26.09% | 26.52% | 88,436.77 |

Selection: K-Means with at least 7% reference membership per cluster and mean resample ARI ≥0.70. Choose the smallest feasible k within 0.025 silhouette of the best. Natural assignment is required.

Selected silhouette 0.3589, mean resample ARI 0.9878. First three PC variance shares are 57.74%, 24.28%, 7.53% (89.55% total). Segment names describe charge levels and modal internet categories.

## Clustering comparisons

| Method and settings | Clusters | Silhouette | DB | CH | Noise | Min share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| kmeans  | 2 | 0.3589 | 1.137 | 656.7 | 0.00% | 46.67% |
| kmeans  | 3 | 0.3639 | 1.062 | 602.2 | 0.00% | 24.44% |
| kmeans  | 4 | 0.2965 | 1.232 | 554.1 | 0.00% | 19.33% |
| kmeans  | 5 | 0.3175 | 1.089 | 541.2 | 0.00% | 17.67% |
| kmeans  | 6 | 0.3199 | 1.081 | 540.1 | 0.00% | 11.44% |
| hierarchical ward | 3 | 0.3369 | 0.979 | 470.7 | 0.00% | 14.89% |
| hierarchical ward | 4 | 0.2881 | 1.224 | 461.6 | 0.00% | 14.89% |
| hierarchical ward | 5 | 0.2920 | 1.174 | 467.2 | 0.00% | 14.89% |
| hierarchical average | 3 | 0.2951 | 0.852 | 225.4 | 0.00% | 0.11% |
| hierarchical average | 4 | 0.3759 | 1.343 | 243.3 | 0.00% | 0.11% |
| hierarchical average | 5 | 0.3643 | 1.166 | 259.3 | 0.00% | 0.11% |
| dbscan ε 0.278, min 8 | 12 | 0.3076 | 0.738 | 229.1 | 39.67% | 0.44% |
| dbscan ε 0.314, min 8 | 12 | 0.2393 | 0.972 | 222.4 | 19.33% | 0.44% |
| dbscan ε 0.406, min 8 | 9 | 0.2519 | 1.150 | 283.6 | 4.44% | 5.00% |
| dbscan ε 0.349, min 16 | 10 | 0.3033 | 0.756 | 274.7 | 30.89% | 1.22% |
| dbscan ε 0.407, min 16 | 9 | 0.2851 | 1.035 | 304.1 | 14.56% | 4.22% |
| dbscan ε 0.495, min 16 | 9 | 0.2546 | 1.134 | 284.4 | 4.00% | 5.00% |

## Value and exposure

Value cuts are 35.50, 79.10, 98.55 source units. The top fifth contributes 31.86% of listed charges and 56.84% of exposure.
Observed cumulative listed charges sum to 16,056,168.70 source units across 7,032 records with known amounts.

| Risk–value quadrant | Customers | Charges | Exposure proxy |
| --- | ---: | ---: | ---: |
| high_value_high_risk | 1,321 | 122,205.90 | 72,004.23 |
| high_value_low_risk | 1,498 | 144,367.95 | 20,329.63 |
| low_value_high_risk | 1,080 | 64,193.25 | 35,834.50 |
| low_value_low_risk | 3,144 | 125,349.50 | 13,034.67 |
| unknown | 0 | 0.00 | 0.00 |

## Scenario planning

Under the explicitly assumed inputs in the JSON report, 1,218 customers qualified and 100 were selected. Spend 1,200.00, modeled retained value 3,211.64, and net benefit 2,011.64 are illustrative source-unit outputs.
SQL reconciliation: **matched**.

The JSON includes performance timings, assumptions, sensitivity, scoped maps, and distribution details. The map sample includes pseudonymous references. Restrict customer-level analysis to authorized users.
