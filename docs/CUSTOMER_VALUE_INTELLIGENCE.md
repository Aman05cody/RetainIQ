# Customer value intelligence

Use percentile rank of known monthly listed charges across the reference reporting cohort as a transparent charge measure. Default tier cuts are the 25th, 60th and 85th quantiles. A tie at a boundary enters the higher tier. Null charge gives an unknown tier and stays out of financial means. Exported tiers are cohort-specific, and filters preserve the originally assigned tier. Report cumulative recorded charges only for customers with a known value and give coverage. This is a listed charge snapshot, with unknown currency and receipts.

RFM needs date of last purchase, purchase count over a window and realized monetary value. An undated tenure field cannot infer recency, and listed monthly charges do not supply frequency. A validated lifetime estimate would need longitudinal transactions, censoring information and retention outcomes.

For an explicitly assumed scenario, customer contribution = listed monthly charge × gross margin × Σₜ₌₁ᴴ [monthly survival^(t−1)/(1+monthly discount)^t]. This discounts assumed surviving contribution and is sensitive to duration and survival. Use `customer_value` in [business.py](../analytics/bi/business.py), and compare the actual snapshot in the [measured report](BUSINESS_INTELLIGENCE_REPORT.md). Scenario contribution is an illustration. The dataset has no validated CLV.
