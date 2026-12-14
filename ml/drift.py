"""Reference-fixed comparisons for features and stored propensity scores."""

import argparse
import json
import math
from bisect import bisect_right
from collections import Counter
from pathlib import Path

REFERENCE_DIR = Path(__file__).resolve().parent / "references"
MIN_KNOWN = 100


def numeric(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def bucket_counts(values, spec):
    if spec["kind"] == "numeric":
        counts = [0] * (len(spec["edges"]) + 2)
        for value in values:
            number = numeric(value)
            idx = len(counts) - 1 if number is None else bisect_right(spec["edges"], number)
            counts[idx] += 1
        return counts

    named = Counter(value for value in values if value is not None)
    known = [named.pop(key, 0) for key in spec["categories"]]
    return [*known, sum(named.values()), len(values) - sum(known) - sum(named.values())]


def distribution(counts, alpha=0.5):
    denominator = sum(counts) + alpha * len(counts)
    return [(value + alpha) / denominator for value in counts]


def compare(values, spec, minimum=MIN_KNOWN):
    current = bucket_counts(values, spec)
    reference = spec["counts"]
    n, m = sum(current), sum(reference)
    known = n - current[-1]
    delta = None
    if known >= minimum and m - reference[-1] >= minimum:
        p, q = distribution(reference), distribution(current)
        if spec["kind"] == "numeric":
            delta = sum((b - a) * math.log(b / a) for a, b in zip(p, q, strict=True))
        else:
            delta = sum(
                (a * math.log2(2 * a / (a + b)) + b * math.log2(2 * b / (a + b))) / 2
                for a, b in zip(p, q, strict=True)
            )
    return {
        "method": "PSI" if spec["kind"] == "numeric" else "Jensen-Shannon divergence",
        "score": delta,
        "sample": n,
        "reference_sample": m,
        "status": "insufficient_data" if delta is None else (
            "review" if delta >= spec["review_threshold"] else "below_review_threshold"
        ),
        "review_threshold": spec["review_threshold"],
        "missing_rate": current[-1] / n if n else None,
        "reference_missing_rate": reference[-1] / m,
        "unseen_rate": current[-2] / n if n and spec["kind"] == "categorical" else None,
    }


def load_reference(version, source_hash):
    from re import fullmatch

    if not isinstance(version, str) or not fullmatch("[0-9a-f]{16}", version):
        return None
    path = REFERENCE_DIR / f"{version}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if data["model_version"] != version or data["source_sha256"] != source_hash:
        return None
    return data


def build_reference(registry, version, destination):
    import numpy as np

    from ml.dataset import partitions
    from ml.inference import InferenceService
    from retainiq.analysis.features import INPUTS

    data, lineage = partitions()
    model = InferenceService.from_registry(registry, version)
    report = json.loads((registry / version / "report.json").read_text(encoding="utf-8"))
    if report["lineage"]["sha256"] != lineage["sha256"]:
        raise ValueError("Training reference does not match the registered split")
    training = data["train"].loc[:, INPUTS]
    records = training.astype(object).where(training.notna(), None).to_dict(orient="records")
    scores = model.predict_batch(records)
    if any("error" in item for item in scores):
        raise ValueError("The reference cohort must satisfy the model feature schema.")
    values = {key: [row[key] for row in records] for key in INPUTS}
    values["propensity"] = [row["churn_probability"] for row in scores]
    fields = {}
    for key, items in values.items():
        if key in {"tenure_months", "monthly_charges", "propensity"}:
            finite = [numeric(i) for i in items]
            finite = [i for i in finite if i is not None]
            edges = sorted({float(e) for e in np.quantile(finite, np.arange(1, 10) / 10)
                            if min(finite) < e < max(finite)})
            spec = {"kind": "numeric", "edges": edges, "review_threshold": 0.25}
        else:
            spec = {
                "kind": "categorical",
                "categories": sorted({item for item in items if item is not None}),
                "review_threshold": 0.10,
            }
        spec["counts"] = bucket_counts(items, spec)
        fields[key] = spec

    payload = {
        "model_version": version,
        "source_sha256": lineage["source_sha256"],
        "split_sha256": lineage["sha256"],
        "reference": "frozen_benchmark_training_partition",
        "fields": fields,
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return len(records)


def main():
    from ml.registry import DEFAULT_REGISTRY

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    count = build_reference(args.registry, args.model, args.output)
    print(f"Wrote aggregate training reference for {count} rows.")


if __name__ == "__main__":
    main()
