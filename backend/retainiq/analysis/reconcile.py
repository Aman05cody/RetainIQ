"""Verify Pandas metrics independently against the Phase 2 PostgreSQL view."""

from decimal import Decimal
from uuid import UUID

import psycopg
from psycopg import sql

from retainiq.analysis.dataset import TARGET

METRIC_FIELDS = {
    "contract": "contract", "internet_service": "internet_service", "payment_method": "payment_method",
}


def reconcile(dsn, import_id, manifest, quality, frame):
    import_id = UUID(str(import_id))
    with psycopg.connect(dsn, connect_timeout=8) as conn:
        conn.execute("set transaction isolation level repeatable read, read only")
        conn.execute("set local statement_timeout = '30s'")
        batch = conn.execute("""
            select source_sha256, processed_sha256, dataset, schema_version
            from retainiq.dataset_imports where id = %s
        """, (import_id,)).fetchone()
        expected = (manifest["sha256"], quality["processed_sha256"], manifest["dataset"],
                    manifest["schema_version"])
        if batch != expected:
            raise ValueError("The PostgreSQL import does not match the verified benchmark lineage.")
        counts = conn.execute("""
            select count(*), count(observed_churn), count(*) filter (where observed_churn),
                   count(monthly_charges), coalesce(sum(monthly_charges),0),
                   coalesce(sum(monthly_charges) filter (where observed_churn),0),
                   avg(monthly_charges), avg(observed_churn::integer)
            from retainiq.analytics_customer_snapshot where import_id = %s
        """, (import_id,)).fetchone()
        cents = (frame["monthly_charges"] * 100).round().astype("Int64")
        totals = (len(frame), int(frame[TARGET].count()), int(frame[TARGET].sum()), int(cents.count()),
                  Decimal(int(cents.sum())) / 100, Decimal(int(cents[frame[TARGET]].sum())) / 100)
        if counts[:6] != totals or abs(float(counts[6]) - float(frame["monthly_charges"].mean())) > 1e-10 or abs(
            float(counts[7]) - float(frame[TARGET].mean())
        ) > 1e-12:
            raise ValueError("PostgreSQL and Pandas portfolio definitions or values differ.")
        checked = {}
        for name, column in METRIC_FIELDS.items():
            query = sql.SQL("""
                select {field}, count(*), count(observed_churn), count(*) filter (where observed_churn),
                       coalesce(sum(monthly_charges),0)
                from retainiq.analytics_customer_snapshot where import_id = %s group by {field}
            """).format(field=sql.Identifier(column))
            actual = {label: (n, labeled, churned, charge)
                      for label, n, labeled, churned, charge in conn.execute(query, (import_id,))}
            grouped = frame.assign(cents=cents).groupby(column, dropna=False)
            benchmark = {label: (len(rows), int(rows[TARGET].count()), int(rows[TARGET].sum()),
                                 Decimal(int(rows["cents"].sum())) / 100)
                         for label, rows in grouped}
            if actual != benchmark:
                raise ValueError(f"PostgreSQL and Pandas groups differ for {name}.")
            checked[name] = len(actual)
    return {"status": "matched", "import_id": str(import_id), "cohort_count_checks": checked,
            "metrics": ["customer count", "label count", "churn proportion", "average monthly charges",
                        "total monthly charges", "observed churn-associated monthly charges"]}
