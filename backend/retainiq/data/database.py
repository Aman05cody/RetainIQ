"""Transactional benchmark loading and RLS-scoped CSV exports."""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

import psycopg
from psycopg import sql

from retainiq.data.pipeline import CONTRACT, DATASET, FIELDS, MAX_BYTES, DatasetError, sha256, verified_manifest, write_json

SNAPSHOT_FIELDS = FIELDS[1:-1]
EXPORTS = {
    "customer_dimension": (
        "select customer.organization_id, customer.customer_id "
        "from retainiq.bi_customer_dimension customer "
        "join retainiq.bi_subscription_dimension subscription using (organization_id, customer_id) "
        "where subscription.import_id = %s order by customer.customer_id"
    ),
    "subscription_dimension": (
        "select * from retainiq.bi_subscription_dimension where import_id = %s order by feature_snapshot_id"
    ),
    "customer_financials": (
        "select * from retainiq.bi_customer_financials where import_id = %s order by feature_snapshot_id"
    ),
    "observed_churn": (
        "select * from retainiq.bi_observed_churn where import_id = %s order by feature_snapshot_id"
    ),
    "prediction_fact": (
        "select * from retainiq.bi_prediction_fact where import_id = %s order by prediction_id"
    ),
}


def create_stage(cursor: psycopg.Cursor) -> None:
    cursor.execute("""
        create temporary table telco_stage on commit drop as
        select
          snapshot.source_row,
          customer.source_customer_key,
          snapshot.gender, snapshot.senior_citizen, snapshot.partner, snapshot.dependents,
          snapshot.tenure_months, snapshot.phone_service, snapshot.multiple_lines,
          snapshot.internet_service, snapshot.online_security, snapshot.online_backup,
          snapshot.device_protection, snapshot.tech_support, snapshot.streaming_tv,
          snapshot.streaming_movies, snapshot.contract, snapshot.paperless_billing,
          snapshot.payment_method, snapshot.monthly_charges, snapshot.total_charges,
          outcome.observed_churn
        from retainiq.customer_feature_snapshots snapshot
        cross join retainiq.customers customer
        cross join retainiq.observed_churn_outcomes outcome
        with no data
    """)


def copy_stage(cursor: psycopg.Cursor, source: Path, expected_hash: str) -> None:
    if source.stat().st_size > MAX_BYTES:
        raise DatasetError("Processed CSV exceeds the 32 MiB limit.")
    digest = hashlib.sha256()
    fields = sql.SQL(", ").join(map(sql.Identifier, ["source_row", *FIELDS]))
    command = sql.SQL("copy pg_temp.telco_stage ({}) from stdin with (format csv, header match)").format(fields)
    with source.open("rb") as handle, cursor.copy(command) as transfer:
        while block := handle.read(64 * 1024):
            digest.update(block)
            transfer.write(block)
    if digest.hexdigest() != expected_hash:
        raise DatasetError("Processed CSV changed after validation. Run prepare again.")


def load(dsn: str, data_dir: Path, organization_id: UUID) -> dict:
    metadata = verified_manifest(data_dir)
    report_path = data_dir / "reports" / DATASET / "quality.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    source = data_dir / "processed" / DATASET / "customers.csv"
    if (
        report["sha256"] != metadata["sha256"]
        or report["schema_version"] != CONTRACT["version"]
        or report["source_rows"] != metadata["row_count"]
        or report["source_columns"] != metadata["column_count"]
        or sha256(source) != report["processed_sha256"]
    ):
        raise DatasetError("Processed CSV or report has changed. Run prepare again.")

    # The connection context commits only after every statement succeeds.
    with psycopg.connect(dsn) as connection, connection.cursor() as cursor:
        cursor.execute("set local statement_timeout = '60s'")
        cursor.execute("select retainiq_private.demo_operator_of(%s)", (organization_id,))
        if not cursor.fetchone()[0]:
            raise DatasetError("Database login lacks active benchmark-import membership in that organization.")
        cursor.execute("""
            insert into retainiq.dataset_imports (
                organization_id, dataset, source_url, source_revision, schema_version, source_sha256,
                processed_sha256, acquired_at, source_rows, source_columns, accepted_rows, rejected_rows
            ) values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            on conflict (organization_id, dataset, schema_version, source_sha256) do nothing
            returning id
        """, (
            organization_id, DATASET, metadata["source_url"], metadata["source_revision"],
            CONTRACT["version"], metadata["sha256"], report["processed_sha256"], metadata["acquired_at"],
            metadata["row_count"], metadata["column_count"], report["accepted_rows"], report["excluded_rows"],
        ))
        imported = cursor.fetchone()
        if imported is None:
            cursor.execute("""
                select id, processed_sha256, accepted_rows from retainiq.dataset_imports
                where organization_id = %s and dataset = %s and schema_version = %s and source_sha256 = %s
            """, (organization_id, DATASET, CONTRACT["version"], metadata["sha256"]))
            existing = cursor.fetchone()
            if existing is None or existing[1] != report["processed_sha256"]:
                raise DatasetError("Existing import has a different processed revision. Use a new schema version.")
            return {"import_id": str(existing[0]), "accepted_rows": existing[2], "status": "already_imported"}

        import_id = imported[0]
        create_stage(cursor)
        copy_stage(cursor, source, report["processed_sha256"])
        cursor.execute("select count(*) from pg_temp.telco_stage")
        if cursor.fetchone()[0] != report["accepted_rows"]:
            raise DatasetError("Processed CSV row count differs from its report.")

        cursor.execute("""
            insert into retainiq.customers (organization_id, source, source_customer_key)
            select %s, %s, source_customer_key from pg_temp.telco_stage
            on conflict (organization_id, source, source_customer_key) do nothing
        """, (organization_id, DATASET))

        snapshot_fields = sql.SQL(", ").join(map(sql.Identifier, SNAPSHOT_FIELDS))
        staged_fields = sql.SQL(", ").join(sql.Identifier("stage", field) for field in SNAPSHOT_FIELDS)
        cursor.execute(sql.SQL("""
            insert into retainiq.customer_feature_snapshots
                (organization_id, customer_id, import_id, source_row, {})
            select customer.organization_id, customer.id, %s, stage.source_row, {}
            from pg_temp.telco_stage stage
            join retainiq.customers customer on customer.source_customer_key = stage.source_customer_key
            where customer.organization_id = %s and customer.source = %s
        """).format(snapshot_fields, staged_fields), (import_id, organization_id, DATASET))
        if cursor.rowcount != report["accepted_rows"]:
            raise DatasetError("Snapshot count differs from the validated input.")

        cursor.execute("""
            insert into retainiq.observed_churn_outcomes (organization_id, feature_snapshot_id, observed_churn)
            select snapshot.organization_id, snapshot.id, stage.observed_churn
            from pg_temp.telco_stage stage
            join retainiq.customer_feature_snapshots snapshot
              on snapshot.organization_id = %s and snapshot.import_id = %s
              and snapshot.source_row = stage.source_row
        """, (organization_id, import_id))
        if cursor.rowcount != report["accepted_rows"]:
            raise DatasetError("Observed outcome count differs from the validated input.")

        cursor.execute("""
            insert into retainiq.audit_logs (organization_id, action, details)
            values (%s, 'dataset_imported', jsonb_build_object('import_id', %s::uuid, 'source_sha256', %s::text))
        """, (organization_id, import_id, metadata["sha256"]))
        return {"import_id": str(import_id), "accepted_rows": report["accepted_rows"], "status": "imported"}


def export(dsn: str, data_dir: Path, import_id: UUID) -> dict:
    destination = data_dir / "reports" / DATASET / "powerbi" / str(import_id)
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination) as scratch, psycopg.connect(dsn) as connection:
        folder = Path(scratch)
        with connection.cursor() as cursor:
            cursor.execute("set transaction isolation level repeatable read, read only")
            cursor.execute("set local statement_timeout = '60s'")
            cursor.execute("set local timezone = 'UTC'")
            cursor.execute("""
                select organization_id, source_sha256 from retainiq.dataset_imports
                where id = %s and dataset = %s and retainiq_private.demo_operator_of(organization_id)
            """, (import_id, DATASET))
            selected = cursor.fetchone()
            if selected is None:
                raise DatasetError("Import unavailable to the current benchmark operator role.")
            for name, query in EXPORTS.items():
                with (folder / f"{name}.csv").open("wb") as stream:
                    with cursor.copy(f"copy ({query}) to stdout with (format csv, header true)", (import_id,)) as transfer:
                        for block in transfer:
                            stream.write(block)
        manifest = {
            "classification": "demo_benchmark",
            "dataset": DATASET,
            "organization_id": str(selected[0]),
            "source_sha256": selected[1],
            "import_id": str(import_id),
            "sha256_by_file": {path.name: sha256(path) for path in sorted(folder.glob("*.csv"))},
        }
        for path in folder.glob("*.csv"):
            path.replace(destination / path.name)
        write_json(destination / "manifest.json", manifest)
    return {**manifest, "directory": str(destination)}
