"""Verify the governed benchmark export without requiring Power BI Desktop."""

import argparse
import csv
import hashlib
import json
import math
import sqlite3
from pathlib import Path


def table(source, name):
    with (source / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def keyed(rows):
    result = {row["customer_ref"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("Unexpected duplicate customer reference")
    return result


def validate(source):
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    for name, expected in manifest["hashes"].items():
        if Path(name).name != name:
            raise ValueError("Manifest path is outside the export directory")
        if hashlib.sha256((source / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Checksum did not match for {name}")

    profiles, charges, predictions, exposure, segments = [
        keyed(table(source, name)) for name in (
            "customer_profiles", "customer_financials", "benchmark_predictions", "financial_exposure",
            "customer_segments",
        )
    ]
    if any(data.keys() != profiles.keys() for data in (charges, predictions, exposure, segments)):
        raise ValueError("Fact references do not match the customer dimension")
    if any(row["observed_churn"] not in ("", "True", "False") for row in predictions.values()):
        raise ValueError("Unexpected observed churn encoding")
    rows = [
        (ref, {"True": 1, "False": 0, "": None}[predictions[ref]["observed_churn"]],
         float(predictions[ref]["propensity"]), predictions[ref]["risk_category"],
         float(charges[ref]["monthly_charges"]), charges[ref]["value_tier"],
         float(exposure[ref]["exposure_proxy"]), segments[ref]["segment_id"])
        for ref in profiles
    ]
    with sqlite3.connect(":memory:") as db:
        db.execute("create table fact(id text primary key,churn integer,score real,risk text,charge real,tier text,exposure real,segment text)")
        db.executemany("insert into fact values(?,?,?,?,?,?,?,?)", rows)
        result = db.execute("""
          select count(*),sum(churn=1),sum(churn=0),avg(churn),sum(charge),avg(charge),
            sum(risk in ('high','critical')),sum(tier in ('high','premium')),avg(score),sum(exposure)
          from fact
        """).fetchone()
        breakdown = db.execute("select segment, count(*), sum(exposure) from fact group by segment").fetchall()

    expected = table(source, "executive_metrics")[0]
    fields = (
        "customers", "observed_churned", "observed_retained_proxy", "observed_churn_proportion",
        "charges_total", "charges_mean", "high_risk_count", "high_value_count", "propensity_mean", "exposure_proxy",
    )
    for field, measured in zip(fields, result, strict=True):
        if not math.isclose(measured, float(expected[field]), rel_tol=1e-9):
            raise ValueError(f"Executive aggregate did not reconcile: {field}")
    expected_segments = {row["segment_id"]: row for row in table(source, "segment_dimension")}
    for segment, count, amount in breakdown:
        values = expected_segments[segment]
        if count != int(values["customers"]) or not math.isclose(amount, float(values["exposure_proxy"]), rel_tol=1e-9):
            raise ValueError(f"Segment aggregate did not reconcile: {segment}")

    for row in table(source, "scenario_analysis"):
        spent, benefit = float(row["spent"]), float(row["net_benefit"])
        if spent and not math.isclose(benefit / spent, float(row["roi"]), rel_tol=1e-9):
            raise ValueError("Scenario ROI did not reconcile")

    return {
        "verified_csvs": len(manifest["hashes"]),
        "executive_totals": dict(zip(fields, result, strict=True)),
        "segments_verified": len(breakdown),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-folder", type=Path, default=Path("data/reports/bi/powerbi"))
    args = parser.parse_args()
    print(json.dumps(validate(args.export_folder), indent=2))
