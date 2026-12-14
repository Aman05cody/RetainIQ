"""Synthetic records in this file are test fixtures only."""

import csv
from pathlib import Path

import pytest

pytest.importorskip("pandas")
pytest.importorskip("numpy")

from retainiq.data import pipeline

BASE = [
    "0001-AAAAA", "Female", "0", "No", "No", "0", "No", "No phone service",
    "No", *["No internet service"] * 6, "Month-to-month", "Yes", "Electronic check",
    "20.50", " ", "No",
]


def fixture_row(key: str, **values) -> list[str]:
    row = BASE.copy()
    row[0] = key
    for name, value in values.items():
        row[pipeline.SOURCE_FIELDS.index(name)] = value
    return row


def write_fixture(path: Path, rows: list[list[str]], header=None) -> Path:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header if header is not None else pipeline.SOURCE_FIELDS)
        writer.writerows(rows)
    return path


def pin_fixture(path: Path, monkeypatch) -> None:
    monkeypatch.setitem(pipeline.CONTRACT, "sha256", pipeline.sha256(path))


def test_header_validation(tmp_path):
    path = write_fixture(tmp_path / "fixture.csv", [BASE], [*pipeline.SOURCE_FIELDS, "personal_email"])
    with pytest.raises(pipeline.DatasetError, match="header"):
        pipeline.read_rows(path)


def test_deterministic_types_and_nullable_total(tmp_path):
    path = write_fixture(tmp_path / "fixture.csv", [
        fixture_row(" 0001-aaaaa ", gender=" female ", Churn=" yEs "),
        fixture_row("0002-AAAAA", tenure="1", TotalCharges="", Churn="No"),
        fixture_row("0003-AAAAA", tenure="120", MonthlyCharges="9000.01", TotalCharges="15.20"),
    ])
    source, rejected = pipeline.read_rows(path)
    accepted, rejected, changes = pipeline.clean(source, rejected)
    assert accepted["source_customer_key"].tolist() == ["0001-AAAAA", "0003-AAAAA"]
    assert accepted["tenure_months"].tolist() == [0, 120]
    assert accepted["monthly_charges"].tolist() == [20.50, 9000.01]
    assert accepted["observed_churn"].tolist() == [True, False]
    assert accepted["total_charges"].isna().tolist() == [True, False]
    assert rejected == {2: ["invalid_total_charges"]}
    assert changes["case_normalized_cells"] == 3


def test_duplicate_and_conflicting_ids(tmp_path):
    path = write_fixture(tmp_path / "fixture.csv", [
        BASE, BASE,
        fixture_row("0002-AAAAA"), fixture_row("0002-AAAAA", Churn="Yes"),
    ])
    source, rejected = pipeline.read_rows(path)
    accepted, rejected, changes = pipeline.clean(source, rejected)
    assert accepted["source_row"].tolist() == [1]
    assert rejected == {
        2: ["duplicate_record"],
        3: ["conflicting_customer_key"],
        4: ["conflicting_customer_key"],
    }
    assert changes["normalized_duplicate_rows"] == 1


def test_invalid_identifier_label_amount_and_service_combinations(tmp_path):
    path = write_fixture(tmp_path / "fixture.csv", [
        ["wrong column count"],
        fixture_row("invalid-key", Churn="maybe", MonthlyCharges="-1", PhoneService="Yes"),
        fixture_row("0001-AAAAA", OnlineSecurity="Yes", tenure="2.5", SeniorCitizen="3"),
    ])
    source, rejected = pipeline.read_rows(path)
    accepted, rejected, _ = pipeline.clean(source, rejected)
    assert accepted.empty
    assert rejected[1] == ["incorrect_column_count"]
    assert set(rejected[2]) == {
        "invalid_source_customer_key", "invalid_observed_churn", "invalid_monthly_charges",
        "inconsistent_phone_service",
    }
    assert set(rejected[3]) == {
        "invalid_tenure_months", "invalid_total_charges", "invalid_senior_citizen",
        "inconsistent_online_security",
    }


def test_acquire_verify_prepare_and_preserve_raw_bytes(tmp_path, monkeypatch):
    fixture = write_fixture(tmp_path / "fixture.csv", [BASE, fixture_row("0002-AAAAA", Churn="Yes")])
    pin_fixture(fixture, monkeypatch)
    data_dir = tmp_path / "data"
    acquired = pipeline.acquire(data_dir, fixture)
    raw = data_dir / "raw" / pipeline.DATASET / pipeline.RAW_NAME
    assert raw.read_bytes() == fixture.read_bytes()
    assert pipeline.acquire(data_dir, fixture) == acquired

    report = pipeline.prepare(data_dir)
    assert report["accepted_rows"] == 2
    assert report["raw_missing_by_field"]["total_charges"] == 2
    assert report["target_distribution"] == {"Yes": 1, "No": 1}
    assert report["observed_churn_proportion"] == .5
    assert pipeline.prepare(data_dir) == report
    assert raw.read_bytes() == fixture.read_bytes()
    raw.write_bytes(raw.read_bytes() + b"altered")
    with pytest.raises(pipeline.DatasetError, match="changed"):
        pipeline.prepare(data_dir)


def test_wrong_checksum_fails_before_raw_publish(tmp_path):
    path = write_fixture(tmp_path / "fixture.csv", [BASE])
    with pytest.raises(pipeline.DatasetError, match="SHA-256"):
        pipeline.acquire(tmp_path / "data", path)
    assert not (tmp_path / "data" / "raw" / pipeline.DATASET / pipeline.RAW_NAME).exists()
