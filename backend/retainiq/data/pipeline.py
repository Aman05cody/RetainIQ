"""Acquire IBM's published benchmark and prepare deterministic analytical artifacts."""

import csv
import hashlib
import json
import shutil
import urllib.request
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import pandas as pd

CONTRACT = json.loads(Path(__file__).with_name("telco.schema.json").read_text(encoding="utf-8"))
COLUMNS = CONTRACT["columns"]
SOURCE_FIELDS = [column["source"] for column in COLUMNS]
FIELDS = [column["name"] for column in COLUMNS]
DATASET = CONTRACT["name"]
RAW_NAME = "Telco-Customer-Churn.csv"
MAX_BYTES = 32 * 1024 * 1024
MAX_ROWS = 100_000
INTERNET_ADDONS = FIELDS[9:15]


class DatasetError(ValueError):
    """An input artifact is incompatible with the pinned dataset contract."""


def sha256(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        json.dump(value, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")
    temporary.replace(path)


def read_rows(path: Path) -> tuple[pd.DataFrame, dict[int, list[str]]]:
    """Read a bounded, strict UTF-8 CSV without skipping malformed record widths."""
    if path.stat().st_size > MAX_BYTES:
        raise DatasetError("Source exceeds the 32 MiB CSV limit.")
    rows, indices, rejected = [], [], {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, strict=True)
        if next(reader, None) != SOURCE_FIELDS:
            raise DatasetError("CSV header differs from the exact IBM contract.")
        for ordinal, record in enumerate(reader, start=1):
            if ordinal > MAX_ROWS:
                raise DatasetError("Source exceeds the 100,000-record limit.")
            if len(record) == len(FIELDS):
                rows.append(record)
                indices.append(ordinal)
            else:
                rejected[ordinal] = ["incorrect_column_count"]
    return pd.DataFrame(rows, index=indices, columns=FIELDS, dtype="string"), rejected


def acquire(data_dir: Path, local_file: Path | None = None) -> dict:
    raw_dir = data_dir / "raw" / DATASET
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw = raw_dir / RAW_NAME
    manifest = raw_dir / "manifest.json"
    if raw.exists():
        if sha256(raw) != CONTRACT["sha256"]:
            raise DatasetError("Existing raw CSV has changed. Preserve it elsewhere before reacquiring.")
        if local_file and sha256(local_file) != CONTRACT["sha256"]:
            raise DatasetError("Local input SHA-256 does not match the pinned source.")
        if manifest.exists():
            return verified_manifest(data_dir)
        method = "verified_existing"
    else:
        method = "verified_local_file" if local_file else "publisher_download"
        opener = local_file.open("rb") if local_file else urllib.request.urlopen(
            CONTRACT["source_url"], timeout=30
        )
        with opener as source:
            with NamedTemporaryFile(dir=raw_dir, delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(source.read(MAX_BYTES + 1))
        try:
            if temporary.stat().st_size > MAX_BYTES or sha256(temporary) != CONTRACT["sha256"]:
                raise DatasetError("Acquired CSV SHA-256 does not match the pinned source.")
            with temporary.open("rb") as source:
                try:
                    with raw.open("xb") as destination:
                        shutil.copyfileobj(source, destination)
                except FileExistsError:
                    if sha256(raw) != CONTRACT["sha256"]:
                        raise DatasetError("Raw CSV changed during acquisition.") from None
                except OSError:
                    raw.unlink(missing_ok=True)
                    raise
        finally:
            temporary.unlink(missing_ok=True)

    frame, malformed = read_rows(raw)
    metadata = {
        "dataset": DATASET,
        "schema_version": CONTRACT["version"],
        "source_url": CONTRACT["source_url"],
        "source_revision": CONTRACT["source_revision"],
        "sha256": CONTRACT["sha256"],
        "acquired_at": datetime.now(UTC).isoformat(),
        "acquisition_method": method,
        "row_count": len(frame) + len(malformed),
        "column_count": len(FIELDS),
    }
    write_json(manifest, metadata)
    return metadata


def verified_manifest(data_dir: Path) -> dict:
    raw_dir = data_dir / "raw" / DATASET
    metadata = json.loads((raw_dir / "manifest.json").read_text(encoding="utf-8"))
    for key in ("source_url", "source_revision", "sha256"):
        if metadata[key] != CONTRACT[key]:
            raise DatasetError("Acquisition manifest differs from the pinned source.")
    if metadata["dataset"] != DATASET or metadata["schema_version"] != CONTRACT["version"]:
        raise DatasetError("Acquisition manifest has the wrong dataset or schema version.")
    if sha256(raw_dir / RAW_NAME) != metadata["sha256"]:
        raise DatasetError("Raw dataset has changed since acquisition.")
    return metadata


def clean(
    source: pd.DataFrame, rejected: dict[int, list[str]]
) -> tuple[pd.DataFrame, dict[int, list[str]], dict[str, int]]:
    trimmed = source.apply(lambda column: column.str.strip())
    normalized = trimmed.copy()
    normalized["source_customer_key"] = trimmed["source_customer_key"].str.upper()
    converted = pd.DataFrame(index=source.index)

    def flag(mask: pd.Series, reason: str) -> None:
        for ordinal in mask[mask.fillna(False)].index:
            rejected.setdefault(int(ordinal), []).append(reason)

    for column in COLUMNS:
        name, kind = column["name"], column["type"]
        value = normalized[name]
        if kind == "identifier":
            valid = value.str.fullmatch(r"[0-9]{4}-[A-Z]{5}")
            converted[name] = value
        elif kind in ("category", "boolean"):
            canonical = {entry.casefold(): entry for entry in column["values"]}
            value = value.str.casefold().map(canonical).astype("string")
            valid = value.notna()
            normalized[name] = value.fillna(trimmed[name])
            converted[name] = value.eq("Yes") if kind == "boolean" else value
        elif kind == "integer":
            format_ok = value.str.fullmatch(r"[0-9]{1,10}")
            number = pd.to_numeric(value.where(format_ok), errors="coerce")
            valid = number.between(0, column["maximum"])
            converted[name] = number.where(valid).astype("Int64")
        else:
            valid = value.str.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,2})?")
            number = pd.to_numeric(value.where(valid), errors="coerce")
            converted[name] = number
            if column.get("nullable") == "tenure_zero":
                valid = valid | (value.eq("") & converted["tenure_months"].eq(0))
        flag(~valid.fillna(False), f"invalid_{name}")

    flag(
        converted["phone_service"].eq("No") != converted["multiple_lines"].eq("No phone service"),
        "inconsistent_phone_service",
    )
    for addon in INTERNET_ADDONS:
        flag(
            converted["internet_service"].eq("No") != converted[addon].eq("No internet service"),
            f"inconsistent_{addon}",
        )

    # Identical normalized records can share an ID. Conflicting valid IDs are quarantined.
    distinct = normalized.drop_duplicates()
    conflicting = distinct["source_customer_key"].duplicated(keep=False)
    flag(
        normalized["source_customer_key"].isin(distinct.loc[conflicting, "source_customer_key"])
        & normalized["source_customer_key"].str.fullmatch(r"[0-9]{4}-[A-Z]{5}"),
        "conflicting_customer_key",
    )
    duplicates = normalized.duplicated()
    flag(duplicates, "duplicate_record")
    accepted = converted.drop(index=list(set(rejected) & set(converted.index)))
    accepted.insert(0, "source_row", accepted.index)
    changes = {
        "whitespace_cells": int(source.ne(trimmed).to_numpy().sum()),
        "case_normalized_cells": int(normalized.ne(trimmed).to_numpy().sum()),
        "accepted_missing_total_charges": int(accepted["total_charges"].isna().sum()),
        "normalized_duplicate_rows": int(duplicates.sum()),
    }
    return accepted, rejected, changes


def numeric_distribution(values: pd.Series) -> dict:
    numbers = values.dropna().to_numpy(dtype=float)
    numbers = numbers[np.isfinite(numbers)]
    if not len(numbers):
        return {"count": 0}
    return {
        **dict(zip(
            ("min", "p25", "median", "p75", "max"),
            map(float, np.quantile(numbers, [0, .25, .5, .75, 1])),
        )),
        "mean": float(np.mean(numbers)),
        "count": len(numbers),
    }


def summarize(source: pd.DataFrame, accepted: pd.DataFrame, rejects: dict, changes: dict) -> dict:
    numeric, raw_numeric, categories = {}, {}, {}
    for column in COLUMNS:
        name = column["name"]
        values = accepted[name].dropna()
        if column["type"] in ("integer", "decimal"):
            raw_numeric[name] = numeric_distribution(
                pd.to_numeric(source[name].str.strip(), errors="coerce")
            )
            numeric[name] = numeric_distribution(values)
        elif column["type"] in ("category", "boolean"):
            groups = values.map({True: "Yes", False: "No"}) if column["type"] == "boolean" else values
            before = source[name].str.strip().str.casefold()
            categories[name] = {
                "raw_nonblank_cardinality": int(before[before.ne("")].nunique()),
                "raw_recognized_counts": {
                    label: int(before.eq(label.casefold()).sum()) for label in column["values"]
                },
                "cardinality": int(values.nunique()),
                "counts": {str(value): int(count) for value, count in groups.value_counts().items()},
            }
    target = categories["observed_churn"]["counts"]
    return {
        "source_columns": len(FIELDS),
        "predictor_candidates": len(FIELDS) - 2,
        "source_rows": len(source) + sum("incorrect_column_count" in reasons for reasons in rejects.values()),
        "accepted_rows": len(accepted),
        "excluded_rows": len(rejects),
        "invalid_rows": sum(any(reason != "duplicate_record" for reason in reasons) for reasons in rejects.values()),
        "raw_exact_duplicate_rows": int(source.duplicated().sum()),
        "raw_missing_by_field": {key: int(value) for key, value in source.apply(lambda col: col.str.strip().eq("")).sum().items()},
        "clean_missing_by_field": {key: int(value) for key, value in accepted[FIELDS].isna().sum().items()},
        "exclusion_reasons": dict(Counter(reason for reasons in rejects.values() for reason in reasons)),
        "changes": changes,
        "raw_parseable_numerical_distributions": raw_numeric,
        "numerical_distributions": numeric,
        "categorical_distributions": categories,
        "target_distribution": target,
        "observed_churn_proportion": target.get("Yes", 0) / len(accepted) if len(accepted) else None,
        "majority_to_minority_ratio": max(target.values()) / min(target.values()) if len(target) == 2 else None,
        "limitations": [
            "Cross-sectional benchmark with an unverified real-world origin and no row-level timestamps or currency codes.",
            "Customer keys and observed churn are excluded from modeling features. Sensitive demographics need a fairness policy.",
            "Charges and service features have unverified pre-outcome timing. Historical trends and a valid 30-day target require new data.",
        ],
        "suitability": "Suitable for descriptive SQL, data engineering and BI practice. Insufficient for production temporal churn validation.",
    }


def markdown_report(report: dict) -> str:
    lines = ["# IBM Telco benchmark quality report", "", f"Source SHA-256: `{report['sha256']}`", ""]
    for field in ("source_rows", "source_columns", "predictor_candidates", "accepted_rows", "excluded_rows",
                  "invalid_rows", "raw_exact_duplicate_rows", "observed_churn_proportion",
                  "majority_to_minority_ratio", "target_distribution", "changes", "exclusion_reasons"):
        lines.append(f"- **{field.replace('_', ' ').capitalize()}** — {report[field]}")
    lines.extend(["", "| Field | Raw missing | Clean missing |", "| --- | ---: | ---: |"])
    for field, count in report["raw_missing_by_field"].items():
        lines.append(f"| {field} | {count} | {report['clean_missing_by_field'][field]} |")
    for heading, key in (("Raw parseable numeric distributions", "raw_parseable_numerical_distributions"),
                         ("Accepted numeric distributions", "numerical_distributions"),
                         ("Categorical distributions", "categorical_distributions")):
        lines.extend(["", f"## {heading}", ""])
        for field, distribution in report[key].items():
            lines.append(f"- **{field}** — `{json.dumps(distribution, sort_keys=True)}`")
    lines.extend(["", "## Limitations and suitability", ""])
    lines.extend(f"- {limit}" for limit in report["limitations"])
    lines.extend(["", report["suitability"], ""])
    return "\n".join(lines)


def prepare(data_dir: Path) -> dict:
    metadata = verified_manifest(data_dir)
    source, invalid = read_rows(data_dir / "raw" / DATASET / RAW_NAME)
    if metadata["row_count"] != len(source) + len(invalid) or metadata["column_count"] != len(FIELDS):
        raise DatasetError("Acquisition dimensions differ from the verified CSV.")
    accepted, rejects, changes = clean(source, invalid)
    if accepted.empty:
        raise DatasetError("No accepted records remain after validation.")
    report = {**summarize(source, accepted, rejects, changes), "sha256": metadata["sha256"],
              "schema_version": CONTRACT["version"]}
    interim = data_dir / "interim" / DATASET
    processed = data_dir / "processed" / DATASET
    reports = data_dir / "reports" / DATASET
    for folder in (interim, processed, reports):
        folder.mkdir(parents=True, exist_ok=True)
    rejects_frame = pd.DataFrame(
        [{"source_row": row, "reasons": "|".join(reasons)} for row, reasons in sorted(rejects.items())],
        columns=["source_row", "reasons"],
    )
    rejects_frame.to_csv(interim / "rejected.csv", index=False, lineterminator="\n")
    with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=processed, delete=False) as handle:
        stage = Path(handle.name)
        accepted.to_csv(handle, index=False, lineterminator="\n", float_format="%.2f")
    clean_file = processed / "customers.csv"
    report["processed_sha256"] = sha256(stage)
    stage.replace(clean_file)
    (reports / "quality.md").write_text(markdown_report(report), encoding="utf-8")
    write_json(reports / "quality.json", report)
    return report
