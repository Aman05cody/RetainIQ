# PCA and map geometry

Fit the weighted input transform on the reference cohort, center it, then fit PCA with full singular-value decomposition. If X is the centered matrix, covariance is XᵀX/(n−1). Eigenvectors give directions of variance, eigenvalues give variance along those directions, and projection onto component j is xᵀvⱼ. Squared singular values divided by n−1 recover covariance eigenvalues. Component loadings exported here are the eigenvector coefficients.

The [measured report](BUSINESS_INTELLIGENCE_REPORT.md) gives the individual and cumulative variance. The scree chart shows per-component information; the loading heatmap shows direction and relative influence in the weighted space. The two- and three-dimensional charts show the same fitted axes. Apply saved preprocessing, centering and loadings to new data. Refit changes the coordinate system, including potential sign flips, so pin a version for every map.

A large explained variance still allows loss of individual relationships. Use full feature space for cluster assignment. t-SNE preserves local neighbors, typically lacks a standard fitted transform, and can distort global distances. UMAP uses a graph and supports a fitted transform in many implementations, but requires tuning and adds a dependency. PCA provides a CPU-friendly linear map with explicit reproducibility and loadings for this phase.
