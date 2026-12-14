# Lecture 33 · MLflow versioning drift and retraining

## Prerequisites

Review the held-out evaluation and calibration lectures. Know what a feature bucket and empirical distribution are.

## Learning objectives

- Separate feature drift, score drift and performance change.
- Explain how to register and promote a candidate with human review.

## Concepts and terminology

MLflow records training inputs, parameters, metrics and artifacts when enabled. The local registry checks hashes and version metadata. A separately reviewed lifecycle CLI records candidate and activation decisions. Keep split identity fixed when using validation results for a direct A/B comparison.

Numeric drift compares fixed training-reference bins with PSI. Categorical drift uses Jensen–Shannon divergence with missing and unknown categories represented. Monitoring reports alerts for review, because changes may come from seasonality, ingestion or a tenant with different customers. No label-free drift metric measures current predictive accuracy.

Capture comparison sample and time scope. The dashboard reads scoped saved predictions and bounded per-process counters. A reviewed rollback requires a verified earlier bundle and a tested activation operation.

## Formula or engineering rule

PSI = sum((qᵢ−pᵢ) ln(qᵢ/pᵢ)). Jensen–Shannon is the average KL divergence from p and q to their midpoint. Smoothing handles empty bins and base two gives a score in bits for Jensen–Shannon.

## Worked example

For illustrative p=(0.8,0.2) and q=(0.6,0.4), ignoring the production smoothing for clarity, PSI is about 0.1962. It is below the configured 0.25 review value even though the distributions visibly differ. The committed training reference used 4,225 actual rows.

## Read the RetainIQ implementation

Open [ml/drift.py](../../../ml/drift.py#L43), lines 43–67. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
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
```

1. bucket_counts compares incoming data using the existing reference specification.
2. The first lines compute incoming and reference sizes plus the count of known incoming observations.
3. When both sides meet the minimum, distribution applies smoothing before natural-log PSI or base-two Jensen–Shannon.
4. The return contract exposes method, sample counts and an explicit insufficient-data or review state.
5. Missing and unseen rates keep data quality readable even when the divergence cannot be calculated.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_09_MLOPS.md](../../../docs/learning/PHASE_09_MLOPS.md)

## Workflow

```mermaid
flowchart LR
    N0["Versioned training reference"] --> N1
    N1["Scoped incoming data"] --> N2
    N2["Drift and quality metrics"] --> N3
    N3["Human investigation"] --> N4
    N4["Reviewed candidate decision"]
```

## Common mistakes

- Automatically replacing the model after a drift alert.
- Using the evaluation holdout to tune new thresholds or candidate guards.

## Debugging

Verify the model version, source hash and training split first. Rehydrate the fixed bucket specification and compare sample sizes. In an incident confirm whether observations came from an overlapping public benchmark or a new private cohort.

## Practice

Describe one review action after a numeric feature shows drift. Then explain what you would need to show recall has declined in production.

### Solution and how to verify it

Inspect per-bucket counts and check whether an upload changed units or added a genuinely new population. For recall, wait for verified matured outcomes for an appropriate scored cohort and use the recorded model versions and positive decision threshold.

## Interview questions

**Can score drift occur without concept drift?**

Yes. A changing input population can change predictions while the conditional outcome relationship stays stable.

**Why is hashing a model file insufficient to trust it?**

A checksum proves identity against trusted metadata. It does not establish that the original file or artifact publisher is safe.

## Quick revision

Track provenance, distinguish warnings from accuracy evidence, and require explicit approval and a rollback path.
