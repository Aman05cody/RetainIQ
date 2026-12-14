"""Mixed-representation unsupervised benchmarking and persistent K-Means/PCA."""

from dataclasses import dataclass
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage
from sklearn.cluster import AgglomerativeClustering, DBSCAN, KMeans
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.metrics import adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score, silhouette_score
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from ml.config import SEED
from ml.inference import validate
from retainiq.analysis.features import INPUTS, engineer_features

NUMERICAL = ["log_tenure", "monthly_charges", "service_count"]
CATEGORICAL = ["contract", "internet_service"]
BINARY = ["phone_service_adopted", "online_security_adopted", "tech_support_adopted",
          "streaming_tv_adopted"]


@dataclass(frozen=True)
class ClusterBudget:
    max_clusters: int = 6
    comparison_rows: int = 900
    repeats: int = 4

    def __post_init__(self):
        if not 3 <= self.max_clusters <= 10 or not 100 <= self.comparison_rows <= 2000 or not 2 <= self.repeats <= 8:
            raise ValueError("Use 3–10 maximum clusters, 100–2,000 comparison rows, and 2–8 repetitions.")


def mixed_features(raw):
    engineered = engineer_features(raw)
    values = pd.DataFrame(index=raw.index)
    values["log_tenure"] = np.log1p(raw["tenure_months"].astype(float))
    values["monthly_charges"] = raw["monthly_charges"].astype(float)
    values["service_count"] = engineered["service_count"].astype(float)
    for name in CATEGORICAL:
        values[name] = raw[name].astype(object).where(raw[name].notna(), np.nan)
    for name in BINARY:
        values[name] = engineered[name].astype(float)
    return values


def preprocessing():
    return Pipeline([
        ("features", FunctionTransformer(mixed_features)),
        ("blocks", ColumnTransformer([
            ("num", Pipeline([("fill", SimpleImputer(keep_empty_features=True)), ("scale", StandardScaler())]), NUMERICAL),
            ("category", Pipeline([("fill", SimpleImputer(strategy="constant", fill_value="Missing", keep_empty_features=True)),
                                   ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), CATEGORICAL),
            ("adopt", SimpleImputer(strategy="most_frequent", keep_empty_features=True), BINARY),
        ], transformer_weights={"num": 1/np.sqrt(3), "category": .85/np.sqrt(2*len(CATEGORICAL)),
                                "adopt": .55/np.sqrt(len(BINARY))})),
    ])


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


def km(points, k, seed=SEED, starts=12):
    return KMeans(n_clusters=k, init="k-means++", n_init=starts, random_state=seed, max_iter=300).fit(points)


def fit_clusters(reference, budget=ClusterBudget()):
    start = perf_counter()
    if len(reference) < max(25, budget.max_clusters*3):
        raise ValueError("Reference cohort is too small for the clustering budget.")
    prep = preprocessing()
    full = np.asarray(prep.fit_transform(reference))
    rng = np.random.default_rng(SEED)
    positions = rng.choice(len(full), min(budget.comparison_rows, len(full)), replace=False)
    compare = full[positions]
    candidates, models = [], {}
    for k in range(2, budget.max_clusters+1):
        model = km(full, k)
        models[k] = model
        anchor = model.predict(compare)
        robust, initializations = [], []
        for repeat in range(budget.repeats):
            other = km(full, k, SEED+repeat+1, starts=1)
            initializations.append(adjusted_rand_score(anchor, other.predict(compare)))
            subset = rng.choice(len(full), int(len(full)*.8), replace=False)
            other = km(full[subset], k, SEED+repeat+1, starts=5)
            robust.append(adjusted_rand_score(anchor, other.predict(compare)))
        sizes = np.bincount(model.labels_, minlength=k)
        row = cluster_metrics(compare, anchor, "kmeans", inertia=float(model.inertia_),
                              iterations=int(model.n_iter_), seed_ari=float(np.mean(initializations)),
                              resample_ari=float(np.mean(robust)), reference_min_share=float(sizes.min()/len(full)),
                              reference_counts=sizes.tolist())
        candidates.append(row)
    for method, metric in (("ward", "euclidean"), ("average", "manhattan")):
        for k in (3, 4, 5):
            labels = AgglomerativeClustering(n_clusters=k, linkage=method, metric=metric).fit_predict(compare)
            candidates.append(cluster_metrics(compare, labels, "hierarchical", linkage=method, metric=metric))
    for minimum in (8, 16):
        distances = NearestNeighbors(n_neighbors=minimum).fit(compare).kneighbors(compare)[0][:, -1]
        for quantile in (.45, .65, .85):
            epsilon = max(float(np.quantile(distances, quantile)), .001)
            labels = DBSCAN(eps=epsilon, min_samples=minimum, n_jobs=1).fit_predict(compare)
            candidates.append(cluster_metrics(compare, labels, "dbscan", epsilon=epsilon, min_samples=minimum))
    feasible = [c for c in candidates if c["family"] == "kmeans" and c["reference_min_share"] >= .07
                and c["resample_ari"] >= .70 and c["silhouette"] is not None]
    if not feasible:
        raise ValueError("No K-Means configuration met the stability and minimum segment size gates.")
    highest = max(r["silhouette"] for r in feasible)
    # Favor coarse interpretation when finer segments offer nearly the same geometry.
    selected = min((r for r in feasible if r["silhouette"] >= highest-.025), key=lambda r: r["clusters"])
    model = models[selected["clusters"]]
    pca = PCA(svd_solver="full").fit(full)
    ranked = sorted(range(model.n_clusters), key=lambda i: (float(model.cluster_centers_[i, 1]), i))
    mapping = {idx: f"S{position:02d}" for position, idx in enumerate(ranked, 1)}
    transformed_names = prep.named_steps["blocks"].get_feature_names_out().tolist()
    return {"preprocessing": prep, "cluster": model, "pca": pca, "mapping": mapping}, {
        "comparison": candidates, "selected": selected, "reference_n": len(full),
        "selection": "K-Means with at least 7% reference membership per cluster and mean resample ARI ≥0.70. "
                     "Choose the smallest feasible k within 0.025 silhouette of the best. Natural assignment is required.",
        "pca_ratio": pca.explained_variance_ratio_.tolist(), "eigenvalues": pca.explained_variance_.tolist(),
        "loading_fields": transformed_names, "loading_vectors": pca.components_[:3].tolist(),
        "training_seconds": perf_counter()-start,
    }, (full, compare, linkage(compare[:min(160, len(compare))], method="ward"))


def project(bundle, rows):
    matrix = bundle["preprocessing"].transform(rows)
    coords = bundle["pca"].transform(matrix)[:, :3]
    labels = bundle["cluster"].predict(matrix)
    projection = pd.DataFrame(coords, columns=["pc1", "pc2", "pc3"], index=rows.index)
    projection["segment_id"] = [bundle["mapping"][label] for label in labels]
    return projection


def project_customer(bundle, record):
    if not isinstance(record, dict):
        raise ValueError("Provide a customer object for projection.")
    known, warnings = validate(record, {})
    return {**project(bundle, pd.DataFrame([known], columns=INPUTS)).iloc[0].to_dict(), "warnings": warnings}
