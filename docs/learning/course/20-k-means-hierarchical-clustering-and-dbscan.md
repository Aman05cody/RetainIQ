# Lecture 20 · K-Means, Hierarchical Clustering and DBSCAN

## Prerequisites

Understand distances, feature scaling and unlabeled observations.

## Learning objectives

- Contrast centroid-based, hierarchical and density-based clustering.
- Interpret silhouette score.
- Explain the selected projection's role.

## Concepts and terminology

K-Means assigns each observation to the nearest center and recomputes each center as the cluster mean. The algorithm optimizes squared distances and can depend on scale and initialization. Hierarchical clustering repeatedly merges or splits groups and can be inspected as a dendrogram. DBSCAN groups dense neighborhoods and permits noise labels, with sensitivity to neighborhood radius and variable density.

RetainIQ evaluates candidates in a fitted mixed feature representation. Use both a quality metric and operationally understandable sizes and profiles. A cluster is a descriptive group produced by an algorithm, not an independently observed market segment.

## Formula or engineering rule

K-Means minimizes Σ||xᵢ−μ_{cᵢ}||². Silhouette s=(b−a)/max(a,b), where a is average same-cluster distance and b is the smallest average distance to a different cluster.

## Worked example

For illustrative points 0, 1, 8, 9, two clusters around 0.5 and 8.5 have squared error 1. For a point with a=1 and b=8.5, silhouette≈0.882. A tiny isolated group can complicate interpretation despite a high average.

## Read the RetainIQ implementation

Open [analytics/bi/segmentation.py](../../../analytics/bi/segmentation.py#L65), lines 65–78. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def cluster_metrics(points, labels, family, **details):
    n = len(labels)
    keep = labels != -1
    counts = np.unique(labels[keep], return_counts=True)[1]
    k = len(counts)
    valid = 2 <= k < int(keep.sum())
    return {
        "family": family, "clusters": k, "sample_rows": n, "noise_share": float((~keep).mean()),
        "min_share": float(counts.min()/n) if k else 0.,
        "silhouette": float(silhouette_score(points[keep], labels[keep], metric=details.get("metric", "euclidean"))) if valid else None,
        "davies_bouldin": float(davies_bouldin_score(points[keep], labels[keep])) if valid else None,
        "calinski_harabasz": float(calinski_harabasz_score(points[keep], labels[keep])) if valid else None,
        **details,
    }
```

1. Count labels and inspect the number of useful clusters before scoring.
2. Handle noise labels explicitly for methods that emit them.
3. Compute silhouette only when the geometry and group counts permit it.
4. Record operational context along with a single headline score.

The companion guide explains the adjacent workflow and its assumptions. [docs/CLUSTERING_EVALUATION.md](../../../docs/CLUSTERING_EVALUATION.md)

## Workflow

```mermaid
flowchart LR
    N0["Unlabeled mixed features"] --> N1
    N1["Fit candidate groups"] --> N2
    N2["Evaluate geometry"] --> N3
    N3["Profile groups"] --> N4
    N4["Save transform"]
```

## Common mistakes

- Comparing clustering algorithms in differently scaled spaces.
- Calling every cluster meaningful.
- Choosing K only to match a desired narrative.

## Debugging

Inspect distribution of group sizes, noise count and selected distance representation. Refit on a scratch experiment with controlled seeds and compare assignments.

## Practice

Use illustrative points 0, 1, 8, 9, 25. Explain why a density method might leave 25 unassigned.

### Solution and how to verify it

Point 25 has no nearby neighbors within a small radius. Under DBSCAN's minimum-neighbor rule it may be labeled noise. A centroid model must assign it somewhere or devote a cluster to it.

## Interview questions

**When is silhouette invalid?**

If there is only one valid cluster, no other cluster exists for b.

**How does DBSCAN differ from K-Means?**

DBSCAN finds dense connected regions and can leave noise instead of requiring every point to belong to a centroid.

## Quick revision

Scale, distance, initialization, noise and actionable group sizes all influence unsupervised analysis.
