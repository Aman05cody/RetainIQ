"""Verified benchmark inputs and the reproducible development split."""

import json
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from retainiq.data import pipeline

ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "data"
TARGET = "observed_churn"
KEY = "source_customer_key"
SEED = 20261212
NUMERIC = ["tenure_months", "monthly_charges", "total_charges"]
SERVICE = ["phone_service", "multiple_lines", *pipeline.INTERNET_ADDONS]
SEGMENTS = ["contract", "payment_method", "gender", "senior_citizen", "partner",
            "dependents", "internet_service", *SERVICE]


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
            or data[KEY].isna().any() or not data[KEY].is_unique or data[TARGET].isna().any()):
        raise pipeline.DatasetError("Benchmark dimensions, labels or customer grain are invalid.")
    return data, manifest, quality


def split_customers(data):
    """Return memberships only. Keep the CSV local and use train for development EDA."""
    if data[KEY].isna().any() or not data[KEY].is_unique or data[TARGET].isna().any():
        raise ValueError("Split requires unique, known customer keys and labels.")
    ordered = data.sort_values(KEY).set_index(KEY)
    train, remaining = train_test_split(
        ordered.index, test_size=.40, random_state=SEED, stratify=ordered[TARGET],
    )
    validation, test = train_test_split(
        remaining, test_size=.50, random_state=SEED, stratify=ordered.loc[remaining, TARGET],
    )
    membership = {key: group for group, keys in (("train", train), ("validation", validation), ("test", test))
                  for key in keys}
    return pd.DataFrame({KEY: ordered.index, "split": [membership[key] for key in ordered.index]})


def training_rows(data, membership):
    train_keys = membership.loc[membership["split"].eq("train"), KEY]
    return data.loc[data[KEY].isin(train_keys)].copy()


def tenure_band(tenure):
    return pd.cut(tenure, [-1, 11, 23, 47, float("inf")], labels=["0–11", "12–23", "24–47", "48+"])


def prepare_context(data):
    return data.assign(tenure_band=tenure_band(data["tenure_months"]))
