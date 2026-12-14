# Clustering evaluation

The reproducible comparison fits K-Means candidates for k = 2 through 6 on all 4,225 reference records by default. Score them on the same seeded sample of 900 reference rows, alongside Ward/Euclidean and average/Manhattan hierarchical fits and a DBSCAN sweep. Use four initialization and four 80% resampling comparisons by default. Adjusted Rand index compares assignments on the common sample after correcting agreement for chance and ignoring label permutations.

- **Inertia** sums squared distances from reference rows to their assigned centroid. It generally falls as k grows. Elbow inspection is a heuristic.
- **Silhouette** averages (b − a)/max(a,b), with a as mean intra-cluster distance and b as the nearest-cluster mean. Use the specified metric for the method. DBSCAN silhouettes omit noise, so compare coverage too.
- **Davies–Bouldin** uses each cluster's worst scatter-to-separation ratio. Lower indicates more compact, separated groups. **Calinski–Harabasz** is the degrees-of-freedom-adjusted between-to-within sum-of-squares ratio. Both summarize Euclidean geometry even for a Manhattan-trained diagnostic candidate.
- **Hierarchical clustering** greedily merges groups. Ward minimizes the increase in within-cluster squared error, and average linkage averages paired distances. The dendrogram shows sampled merge heights rather than time.
- **DBSCAN** expands neighborhoods with at least a specified number of points within ε. ε comes from quantiles of the sample's k-nearest-neighbor distances. Cluster fragmentation and noise vary with ε and scale.

Eligibility requires a natural new-record assignment, minimum 7% reference cluster membership, and mean resample ARI ≥ 0.70. The engine chooses the smallest eligible k within 0.025 silhouette of the best eligible score. In this run k=2 and k=3 have close silhouette and high stability. Two segments simplify descriptions and keep both groups sizeable. The sampled hierarchical and density diagnostics lack a validated new-record assignment strategy. See the [actual comparison table](BUSINESS_INTELLIGENCE_REPORT.md).
