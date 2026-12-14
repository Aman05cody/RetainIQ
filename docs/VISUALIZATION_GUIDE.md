# RetainIQ visualization guide

The [figure module](../backend/retainiq/analysis/visuals.py) uses a warm paper ground, dark ink, teal and rust for outcome comparison, and readable system-available typography. Limit gridlines, label source units, and use text annotations alongside color. Matplotlib handles export and axis controls, Seaborn provides statistical geoms, and Plotly supplies an offline interactive contract comparison with cohort sizes in hover and legend toggles.

| Chart / future dashboard view | Specification and interpretation |
| --- | --- |
| Outcome and missingness counts | Zero-based bars with explicit outcome or field labels. Show counts. State analysis scope. |
| Charge distribution and tenure by outcome | Histogram with KDE for shape, violin and quartiles for tenure. Keep axes in measured units. Bound tenure density to observed support. |
| Contract × tenure | Heatmap on a fixed 0–100% domain. Pair each rate with its denominator. Interactive bars carry the same groups and counts. |
| Numeric association | Spearman heatmap with a fixed −1 to +1 scale. Keep numeric field names and values visible. |
| Support comparison | Horizontal bars, denominator in each label, fixed common 0–100% domain. Exclude ineligible accounts before calculating the rate. |
| Charge concentration | Sorted cumulative curve, equal-share diagonal, and a top-20% reference. Use percentages on both axes. |
| Training feature coverage | Separate training-only count chart. No comparison against test outcomes. |

Export under `data/reports/figures/` with eight PNGs and an offline HTML chart. Place the cohort definition and metric name beside any reused figure. Offer a data table for accessible frontend equivalents. A dark variant is optional when a frontend surface needs it.
