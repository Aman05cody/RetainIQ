# Lecture 04 · NumPy and Pandas on the Actual Dataset

## Prerequisites

Know lists, dictionaries, numbers and CSV columns.

## Learning objectives

- Identify an array, Series and DataFrame.
- Use null-aware aggregation and Boolean selection.
- Inspect the real benchmark without losing lineage.

## Concepts and terminology

A NumPy array stores values in a regular typed shape and supports array-wide operations. Pandas adds labels to one-dimensional Series and two-dimensional DataFrames. Boolean Series select matching rows. Pandas treats absent values differently from the ordinary number zero or the empty string.

Choose dtypes appropriate to meaning. Identifiers are text, even when they look numeric. Meaningful numerical operations apply to quantities like tenure, not to identifier strings. Read the verified export through the project's loader before attempting comparisons across phases.

## Formula or engineering rule

For n observed charges xᵢ, the mean is Σxᵢ/n. A DataFrame shape counts all rows, but the reduction can have a smaller valid count.

## Worked example

Illustrative charges 40, missing and 80 give mean (40 + 80)/2 = 60. After replacing missing with zero the mean becomes 40. The change is an imputation decision, not a repair of the observed average. The benchmark reports observed average monthly charges of about 64.76 source units.

## Read the RetainIQ implementation

Open [backend/retainiq/analysis/dataset.py](../../../backend/retainiq/analysis/dataset.py#L22), lines 22–31. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def load_verified(data_dir=DATA_DIR):
    manifest = pipeline.verified_manifest(data_dir)
    quality = json.loads((data_dir / "reports" / pipeline.DATASET / "quality.json").read_text(encoding="utf-8"))
    cleaned = data_dir / "processed" / pipeline.DATASET / "customers.csv"
    if (quality["sha256"] != manifest["sha256"]
            or quality["schema_version"] != manifest["schema_version"]
            or pipeline.sha256(cleaned) != quality["processed_sha256"]):
        raise pipeline.DatasetError("Benchmark lineage or checksum mismatch. Run Phase 2 prepare.")
    data = pd.read_csv(cleaned, dtype={KEY: "string", TARGET: "boolean"})
    if (list(data.columns) != ["source_row", *pipeline.FIELDS] or len(data) != quality["accepted_rows"]
```

1. The loader opens the pinned source description and quality report.
2. It resolves the exact data path rather than scanning for a similar CSV.
3. It compares hashes before downstream work.
4. It starts with the same verified dataset across EDA and training.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_02_DATA_ENGINEERING.md](../../../docs/learning/PHASE_02_DATA_ENGINEERING.md)

## Workflow

```mermaid
flowchart LR
    N0["CSV and hashes"] --> N1
    N1["Typed DataFrame"] --> N2
    N2["Boolean masks"] --> N3
    N3["Null-aware summaries"]
```

## Common mistakes

- Using a mean without knowing what was dropped.
- Calling a slice copy-on-write action and assuming it updated the original frame.
- Converting identifiers to floats.

## Debugging

Print series.dtype, value_counts with dropna=False, and a small approved subset. Use isna explicitly and verify array shapes before joining or broadcasting.

## Practice

Find benchmark row count and mean charge from the processed file, then compare count and size for total_charges.

### Solution and how to verify it

Use len(frame) for rows and frame["monthly_charges"].mean(). For total_charges, size includes all 7,043 rows whereas count excludes nulls. The executive reconciliation gives 7,032 known cumulative charge records.

## Interview questions

**Why prefer labeled DataFrames for ETL?**

Column names and explicit dtypes make joins and missing-value behavior easier to inspect.

**How can vectorization change performance?**

Applying a compiled vector operation can avoid a Python loop, but memory allocation and copy costs still matter.

## Quick revision

Index and dtype guide the interpretation. Valid counts matter as much as aggregate values.
