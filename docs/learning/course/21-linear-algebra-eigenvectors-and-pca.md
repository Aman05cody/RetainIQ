# Lecture 21 · Linear Algebra, Eigenvectors and PCA

## Prerequisites

Understand vectors, mean-centered values, covariance and dot products.

## Learning objectives

- Explain how a covariance matrix defines PCA directions.
- Project a centered point using eigenvectors.
- Interpret variance explained without overstating distances.

## Concepts and terminology

A covariance matrix describes joint variation among centered feature columns. An eigenvector is a direction that only scales under a matrix. For a covariance matrix, its eigenvalue equals variance in that direction. PCA keeps the directions with largest variance and expresses observations through their dot products with those directions.

RetainIQ first transforms mixed numerical and categorical fields from the same pinned fit. It projects customers using that saved transformation. Rendering rescales the coordinates for a shared axis unit. PCA signs are arbitrary under a new fit; retain the same fitted bundle when comparing users across views.

## Formula or engineering rule

Cov(X)=XᵀX/(n−1) for centered X. For unit eigenvector v, coordinate z=x·v. Explained variance ratio for component j is λⱼ/Σλ.

## Worked example

Illustrative covariance diag(9,1) has principal directions (1,0) and (0,1). Point (3,2) projects to coordinates (3,2), and the first component explains 9/10=90%. The actual first three benchmark components explain 57.74%, 24.28% and 7.53%.

## Read the RetainIQ implementation

Open [analytics/bi/segmentation.py](../../../analytics/bi/segmentation.py#L144), lines 144–152. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def project(bundle, rows):
    matrix = bundle["preprocessing"].transform(rows)
    coords = bundle["pca"].transform(matrix)[:, :3]
    labels = bundle["cluster"].predict(matrix)
    projection = pd.DataFrame(coords, columns=["pc1", "pc2", "pc3"], index=rows.index)
    projection["segment_id"] = [bundle["mapping"][label] for label in labels]
    return projection


```

1. Transform new rows with the fitted preprocessing stored in the bundle.
2. Use the fitted PCA to preserve reference directions.
3. Predict cluster assignments in the model-compatible space.
4. Attach projected features and fitted group IDs for visualization.

The companion guide explains the adjacent workflow and its assumptions. [docs/CUSTOMER_MAP_DATA_CONTRACT.md](../../../docs/CUSTOMER_MAP_DATA_CONTRACT.md)

## Workflow

```mermaid
flowchart LR
    N0["Mixed features"] --> N1
    N1["Fitted transform"] --> N2
    N2["PCA coordinates"] --> N3
    N3["Shared display scale"] --> N4
    N4["Interactive map"]
```

## Common mistakes

- Fitting a new scaler or PCA per browser filter.
- Treating distance after projection as an exact distance in the original space.
- Interpreting variance explained as predictive performance.

## Debugging

Check that the first three component indices are in the correct order and verify the dataset and segmentation versions. Use a fixed query to compare 2D and 3D point identities.

## Practice

Project vector (2,2) onto unit vector (1,1)/√2 and compute the squared residual if this is the sole kept direction.

### Solution and how to verify it

The coordinate is 4/√2=2√2. The vector lies exactly on the retained direction, so its reconstruction is (2,2) and squared residual is zero.

## Interview questions

**Why standardize input before PCA in some cases?**

Large unnormalized units can dominate covariance even when the variation is not semantically important.

**Is PCA supervised?**

PCA maximizes feature variance without using outcome labels.

## Quick revision

PCA is an unsupervised coordinate system. Compare points only under the same fitted representation.
