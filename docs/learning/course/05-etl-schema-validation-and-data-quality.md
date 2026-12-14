# Lecture 05 · ETL, Schema Validation and Data Quality

## Prerequisites

Understand typed columns and missing values from Lecture 04.

## Learning objectives

- Distinguish raw, staged and validated data.
- Define source lineage, validation and duplicate handling.
- Explain idempotent imports.

## Concepts and terminology

Extract reads approved bytes. Transform canonicalizes field formats and validates the target contract. Load assigns accepted rows to an immutable import record and persists reporting metadata. A stable source fingerprint lets an operator identify the exact input without exposing it in logs.

Validation keeps rejecting or reporting problematic rows separate from changing their meaning. Deduplication policies require a known customer key and an explicit time rule; RetainIQ uses a verified cross-sectional input. Regular imputation belongs in model preprocessing when inference requires complete signals.

## Formula or engineering rule

One practical reconciliation is source rows = accepted + rejected when source records are counted once. A SHA-256 digest maps the complete byte sequence to one reproducibility check.

## Worked example

In an illustrative import of 18 rows, 16 pass and two have an unsupported field value. The quality report still accounts for all 18. Retrying the same immutable content and operation key should return the same accepted import rather than creating two snapshots.

## Read the RetainIQ implementation

Open [backend/retainiq/data/pipeline.py](../../../backend/retainiq/data/pipeline.py#L31), lines 31–39. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
def sha256(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
```

1. The hash helper operates on bytes from the supplied path.
2. Reading a file in chunks can handle a large file without keeping it all in memory.
3. The resulting digest is compared with trusted manifests.
4. Follow the validator separately to see the allowed normalization rules.

The companion guide explains the adjacent workflow and its assumptions. [docs/ETL_PIPELINE.md](../../../docs/ETL_PIPELINE.md)

## Workflow

```mermaid
flowchart LR
    N0["Raw CSV"] --> N1
    N1["Contract validation"] --> N2
    N2["Accept or reject"] --> N3
    N3["Transactional import"] --> N4
    N4["Quality report"]
```

## Common mistakes

- Treating a blank numeric amount as observed zero.
- Conflating a validation run with a committed import.
- Dropping rejected records without producing reason counts.

## Debugging

Check the exact CSV header, Unicode encoding, rejected row summary and tenant job status. Retest with a tiny fixture and preserve the original input.

## Practice

Trace validation and import for a two-row fixture. Add a malformed field and predict which counts change.

### Solution and how to verify it

Submit to the validation endpoint first and inspect its accepted and rejected counts. Queue only after reviewing the result. The rejected field should affect the row count/status, while source row count and immutable input bytes remain traceable.

## Interview questions

**How does idempotency differ from deduplication?**

Idempotency prevents repeated requests from producing multiple committed side effects. Deduplication detects repeated source records within or across inputs.

**Why keep a raw fingerprint?**

It proves which input produced a result and detects unexpected changes without storing raw values in logs.

## Quick revision

Extract, transform, validate and load are distinct decisions. Every accepted/rejected row needs auditable lineage.
