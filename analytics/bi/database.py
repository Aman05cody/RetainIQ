"""Benchmark run persistence with import lineage and SQL/Python checks."""

from math import isclose
from uuid import UUID

import psycopg
from psycopg.types.json import Jsonb

from analytics.bi.business import grouped, metrics


def verify_rollups(cursor, run_id, frame):
    cursor.execute("""
    select metric_group,group_name,customers,label_count,observed_churned,charges_total,exposure_proxy,
           observed_churn_proportion,propensity_mean,currency_code,charges_count
    from retainiq.bi_benchmark_rollups where run_id=%s
    """, (run_id,))
    actual = {(row[0], row[1]): row[2:] for row in cursor}
    expected = {("portfolio","all"):metrics(frame)}
    for group, field in (("segment","segment_id"), ("risk","risk_category"), ("contract","contract"),
                         ("value","value_tier"), ("quadrant","quadrant")):
        expected.update({(group,row["group"]):row for row in grouped(frame,field)})
    if actual.keys() != expected.keys():
        raise ValueError("SQL/Python rollup groups differ.")
    for key, row in expected.items():
        record = actual[key]
        required = [row["customers"], row["label_count"], row["observed_churned"], row["charges_total"],
                    row["exposure_proxy"], row["observed_churn_proportion"], row["propensity_mean"]]
        if (any(value is None and expected_value is not None or value is not None and (
            expected_value is None or not isclose(float(value), expected_value, rel_tol=1e-11, abs_tol=1e-8)
        ) for value,expected_value in zip(record[:7],required))
                or record[7] is not None or record[8] != row["charges_count"]):
            raise ValueError(f"SQL/Python metrics differ for {key}.")
    return len(actual)


def publish(dsn, import_id, run_key, lineage, model_version, segmentation_version, profiles, frame, config):
    with psycopg.connect(dsn, connect_timeout=8) as connection, connection.cursor() as cursor:
        cursor.execute("set local statement_timeout='60s'")
        cursor.execute("""
            select organization_id,source_sha256,processed_sha256,accepted_rows,dataset
            from retainiq.dataset_imports where id=%s
        """, (UUID(str(import_id)),))
        source=cursor.fetchone()
        if source is None or source[1:] != (lineage["source_sha256"], lineage["processed_sha256"], len(frame), "ibm-telco-churn"):
            raise ValueError("Database import unavailable or lineage and dimensions differ.")
        org=source[0]
        cursor.execute("""
            insert into retainiq.model_versions (organization_id,name,version)
            values (%s,'IBM Telco benchmark propensity',%s)
            on conflict (organization_id,name,version) do nothing
        """, (org,model_version))
        cursor.execute("""
            select id from retainiq.model_versions
            where organization_id=%s and name='IBM Telco benchmark propensity' and version=%s
        """, (org,model_version))
        model_id=cursor.fetchone()[0]
        cursor.execute("""
            insert into retainiq.bi_runs (organization_id,import_id,model_version_id,segmentation_version,run_key,config)
            values (%s,%s,%s,%s,%s,%s) on conflict (organization_id,import_id,run_key) do nothing returning id
        """, (org,import_id,model_id,segmentation_version,run_key,Jsonb(config)))
        first=cursor.fetchone()
        if first:
            run_id=first[0]
            cursor.executemany("""
                insert into retainiq.bi_segments values (%s,%s,%s,%s)
            """, [(org,run_id,profile["segment_id"],profile["segment_name"]) for profile in profiles])
            cursor.execute("""
                create temporary table bi_stage(
                  source_row integer primary key, customer_ref text, segment_id text, propensity numeric,
                  risk_category text, value_tier text, quadrant text, priority_rank integer
                ) on commit drop
            """)
            fields=["source_row","customer_ref","segment_id","propensity","risk_category","value_tier","quadrant","priority_rank"]
            with cursor.copy("copy pg_temp.bi_stage from stdin") as transfer:
                for row in frame[fields].itertuples(index=False,name=None):
                    transfer.write_row(row)
            cursor.execute("""
                insert into retainiq.bi_benchmark_scores
                select %s,%s,%s,snapshot.id,stage.segment_id,stage.customer_ref,stage.propensity,
                       stage.risk_category,stage.value_tier,stage.quadrant,stage.priority_rank
                from pg_temp.bi_stage stage join retainiq.customer_feature_snapshots snapshot
                  on snapshot.source_row=stage.source_row and snapshot.organization_id=%s and snapshot.import_id=%s
            """, (org,run_id,import_id,org,import_id))
            if cursor.rowcount != len(frame):
                raise ValueError("Scoped snapshot join did not cover the cohort.")
        else:
            cursor.execute("select id from retainiq.bi_runs where organization_id=%s and import_id=%s and run_key=%s",
                           (org,import_id,run_key))
            run_id=cursor.fetchone()[0]
        checked=verify_rollups(cursor,run_id,frame)
        return {"status":"matched","run_id":str(run_id),"rollup_count":checked,"inserted":bool(first)}
