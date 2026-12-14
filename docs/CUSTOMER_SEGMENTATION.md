# Customer segmentation

The [segmentation module](../analytics/bi/segmentation.py) represents similar subscription snapshots in a common feature space. K-Means is unsupervised. It receives no observed churn, propensity, customer IDs, demographics or target-derived values. Fit uses the saved Phase 3 training customers as a reproducible reference. Read the [measured segment profiles](BUSINESS_INTELLIGENCE_REPORT.md) for portfolio descriptions. No supervised estimator or evaluation artifact was modified.

| Input block | Representation and intended contribution |
| --- | --- |
| Numerical | log(1 + tenure), listed monthly charges, and count of adopted services. Median fill and standardization support common scales. Log transforms tenure so equal multiplicative changes are closer. |
| Nominal | Contract and internet type use one-hot distances, with a missing sentinel and unseen ignored after validation. Their low cardinality is known. Payment type is a preference, with unavailable transaction behavior, and is omitted from this representation. |
| Adoption | Phone, online security, technical support and streaming TV are 0/1, with mode imputation for missing. A small weighted block limits re-counting bundle breadth. |

For the fitted vector x, distance is √Σ(xᵢ−yᵢ)². Block weights are 1/√3 for standardized numerics, 0.85/√4 for nominal one-hot dimensions, and 0.55/√4 for adoption flags. Two different values of a nominal field otherwise contribute two squared unit differences. Weighting caps binary and nominal blocks relative to standardized numbers. This lets Euclidean distances carry declared business meaning. Gower would average heterogeneous per-field dissimilarities and K-Prototypes would blend numeric and categorical objectives. Both are alternatives if representation or stability changes. Weighted one-hot keeps dependencies small and supports a shared PCA transform.

K-Means++ favors dispersed starting centers. Alternate nearest-center assignment and centroid mean updates until convergence or the iteration budget. Segment IDs S01… are ordered by fitted mean standardized charges. Each segmentation version has its own IDs and meaning. Names use charge level relative to the portfolio and the modal internet service, which describes the group without saying all its members have that product. Churn and score profiles are joined after fitting. Service adoption proportions use all segment customers. Structural ineligibility counts as no adoption. The descriptive 95% Wilson interval uses the observed-label denominator.
