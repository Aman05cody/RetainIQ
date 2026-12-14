"""Bounded, private CSV ingestion reusing the Phase 2 contract."""

import csv
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

from psycopg import sql
from psycopg.types.json import Jsonb

from retainiq.api.errors import ApiError

MAX_BYTES = 2_000_000
MAX_ROWS = 10_000


def process(content):
    from retainiq.data.pipeline import DatasetError, clean, read_rows, summarize

    if len(content) > MAX_BYTES:
        raise ApiError(413, "file_too_large", "The CSV limit is 2 MB.")
    if not content or b"\x00" in content:
        raise ApiError(
            422,
            "invalid_csv",
            "Provide a nonempty UTF-8 CSV matching the supported header.",
        )
    with TemporaryDirectory() as folder:
        path = Path(folder) / "dataset.csv"
        path.write_bytes(content)
        try:
            raw, malformed = read_rows(path)
            if len(raw) + len(malformed) > MAX_ROWS:
                raise ApiError(413, "row_limit", "The CSV limit is 10,000 records.")
            accepted, rejected, changes = clean(raw, malformed)
            summary = (
                summarize(raw, accepted, rejected, changes)
                if len(accepted)
                else {
                    "source_rows": len(raw) + len(malformed),
                    "accepted_rows": 0,
                    "excluded_rows": len(rejected),
                    "source_columns": len(raw.columns),
                    "raw_missing_by_field": {
                        col: int(raw[col].str.strip().eq("").sum()) for col in raw
                    },
                }
            )
        except (DatasetError, csv.Error, UnicodeError) as error:
            raise ApiError(
                422,
                "invalid_csv",
                "The CSV is malformed or does not match the supported header.",
            ) from error
    summary["source_sha256"] = hashlib.sha256(content).hexdigest()
    summary["invalid_preview"] = [
        {"row": number, "reasons": reasons}
        for number, reasons in sorted(rejected.items())[:25]
    ]
    summary["preview_truncated"] = len(rejected) > 25
    summary["partial_import"] = bool(len(rejected))
    return accepted, summary


def ingest(store, content):
    from retainiq.data.database import SNAPSHOT_FIELDS, create_stage
    from retainiq.data.pipeline import FIELDS
    from retainiq.repositories.store import checked

    data, result = process(content)
    if not len(data):
        raise ApiError(422, "empty_import", "No valid customer records were found.")
    processed = data.to_csv(
        index=False, lineterminator="\n", float_format="%.2f"
    ).encode()
    checksum = hashlib.sha256(processed).hexdigest()
    cursor = store.connection.cursor()
    cursor.execute(
        """
        insert into retainiq.dataset_imports(organization_id,dataset,source_url,source_revision,schema_version,
           source_sha256,processed_sha256,acquired_at,source_rows,source_columns,accepted_rows,rejected_rows)
        values (%s,'tenant_csv','private-upload','csv-v1','1',%s,%s,now(),%s,%s,%s,%s)
        on conflict(organization_id,dataset,schema_version,source_sha256) do nothing returning id
    """,
        (
            store.org,
            result["source_sha256"],
            checksum,
            result["source_rows"],
            result["source_columns"],
            result["accepted_rows"],
            result["excluded_rows"],
        ),
    )
    found = cursor.fetchone()
    if not found:
        old = checked(
            cursor.execute(
                """select id,processed_sha256 from retainiq.dataset_imports where organization_id=%s
                          and dataset='tenant_csv' and schema_version='1' and source_sha256=%s""",
                (store.org, result["source_sha256"]),
            ).fetchone()
        )
        if old["processed_sha256"] != checksum:
            raise ApiError(
                409,
                "version_conflict",
                "The same source has a different processed version.",
            )
        return {
            "dataset_id": str(old["id"]),
            "status": "already_imported",
            "accepted_rows": len(data),
        }
    imported = found["id"]
    create_stage(cursor)
    fields = sql.SQL(", ").join(map(sql.Identifier, ["source_row", *FIELDS]))
    with cursor.copy(
        sql.SQL(
            "copy pg_temp.telco_stage ({}) from stdin with (format csv,header match)"
        ).format(fields)
    ) as transfer:
        transfer.write(processed)
    cursor.execute(
        """
        insert into retainiq.customers(organization_id,source,source_customer_key)
        select %s,'tenant_csv',source_customer_key from pg_temp.telco_stage on conflict do nothing
    """,
        (store.org,),
    )
    cursor.execute(
        sql.SQL("""
        insert into retainiq.customer_feature_snapshots(organization_id,customer_id,import_id,source_row,{})
        select c.organization_id,c.id,%s,t.source_row,{}
        from pg_temp.telco_stage t join retainiq.customers c on c.source_customer_key=t.source_customer_key
        where c.organization_id=%s and c.source='tenant_csv'
    """).format(
            sql.SQL(", ").join(map(sql.Identifier, SNAPSHOT_FIELDS)),
            sql.SQL(", ").join(sql.Identifier("t", field) for field in SNAPSHOT_FIELDS),
        ),
        (imported, store.org),
    )
    if cursor.rowcount != len(data):
        raise ApiError(
            409, "import_conflict", "The scoped customer join changed during ingestion."
        )
    cursor.execute(
        """
        insert into retainiq.observed_churn_outcomes(organization_id,feature_snapshot_id,observed_churn)
        select s.organization_id,s.id,t.observed_churn from pg_temp.telco_stage t join retainiq.customer_feature_snapshots s
          on t.source_row=s.source_row where s.organization_id=%s and s.import_id=%s
    """,
        (store.org, imported),
    )
    if cursor.rowcount != len(data):
        raise ApiError(
            409, "import_conflict", "Observed labels did not match the validated rows."
        )
    cursor.execute(
        "insert into retainiq.api_import_reports values(%s,%s,%s)",
        (store.org, imported, Jsonb(result)),
    )
    return {
        "dataset_id": str(imported),
        "status": "imported",
        "accepted_rows": len(data),
        "rejected_rows": result["excluded_rows"],
    }
