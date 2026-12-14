"""Read the Phase 3 partitions and isolate calibration from decision selection."""

import json

import pandas as pd
from sklearn.model_selection import train_test_split

from retainiq.analysis.dataset import DATA_DIR, KEY, TARGET, load_verified
from retainiq.data.pipeline import sha256
from ml.config import SEED


def partitions(data_dir=DATA_DIR):
    rows, source, quality = load_verified(data_dir)
    split_dir = data_dir / "processed" / "eda"
    manifest = json.loads((split_dir / "split_manifest.json").read_text(encoding="utf-8"))
    split = split_dir / "splits.csv"
    if (manifest["sha256"] != sha256(split) or manifest["seed"] != SEED
            or manifest["source_sha256"] != source["sha256"]
            or manifest["processed_sha256"] != quality["processed_sha256"]):
        raise ValueError("Phase 3 split integrity or lineage verification failed.")
    keys = pd.read_csv(split, dtype={KEY: "string"})
    counts = keys["split"].value_counts().to_dict()
    if (set(counts) != {"train", "validation", "test"} or counts != manifest["counts"]
            or not keys[KEY].is_unique or set(keys[KEY]) != set(rows[KEY])):
        raise ValueError("Saved split must partition the verified customer records exactly once.")
    joined = rows.merge(keys, on=KEY, validate="one_to_one").sort_values(KEY).set_index(KEY)
    result = {key: group.drop(columns="split").copy()
              for key, group in joined.groupby("split")}
    validation = result.pop("validation")
    calibration, tuning = train_test_split(validation, test_size=.50, random_state=SEED,
                                            stratify=validation[TARGET])
    return {**result, "calibration": calibration, "validation": tuning}, manifest
