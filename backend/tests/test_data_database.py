"""Exercise real PostgreSQL using isolated, explicitly synthetic test records."""

import csv
import json
import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import UUID, uuid4

import pytest

psycopg = pytest.importorskip("psycopg")
pytest.importorskip("pandas")
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.errors import CheckViolation, ForeignKeyViolation, InsufficientPrivilege, InvalidTextRepresentation

from retainiq.data import database, pipeline
from test_data_pipeline import fixture_row, pin_fixture, write_fixture

ROOT = Path(__file__).resolve().parents[2]
DEMO, OTHER, PRIVATE = [UUID(f"ab000000-0000-4000-8000-00000000000{i}") for i in range(1, 4)]
ANALYST, OWNER, VIEWER = [UUID(f"cd000000-0000-4000-8000-00000000000{i}") for i in range(1, 4)]


@pytest.fixture(scope="module")
def postgres():
    admin = os.environ.get("RETAINIQ_TEST_ADMIN_DSN")
    if not admin:
        pytest.skip("Set RETAINIQ_TEST_ADMIN_DSN to a disposable local PostgreSQL admin DSN.")
    if conninfo_to_dict(admin).get("host") not in {"localhost", "127.0.0.1", "::1"}:
        pytest.fail("Integration tests require an explicitly local PostgreSQL host.")
    suffix = uuid4().hex[:10]
    db, role = f"retainiq_test_{suffix}", f"retainiq_operator_{suffix}"
    password = secrets.token_hex(24)
    db_dsn = make_conninfo(admin, dbname=db)
    operator_dsn = make_conninfo(db_dsn, user=role, password=password)
    with psycopg.connect(admin, autocommit=True) as setup:
        setup.execute(sql.SQL("create database {}").format(sql.Identifier(db)))
        try:
            with psycopg.connect(db_dsn, autocommit=True) as connection:
                connection.execute((ROOT / "supabase/local/bootstrap.sql").read_text())
                for migration in sorted((ROOT / "supabase/migrations").glob("*.sql")):
                    connection.execute(migration.read_text())
                connection.execute(sql.SQL("create role {} login in role retainiq_ingest password {}").format(
                    sql.Identifier(role), sql.Literal(password)
                ))
                for actor in (ANALYST, OWNER, VIEWER):
                    connection.execute("insert into auth.users (id) values (%s)", (actor,))
                    connection.execute("insert into retainiq.user_profiles (user_id) values (%s)", (actor,))
                for org, kind in ((DEMO, "demo"), (OTHER, "demo"), (PRIVATE, "private")):
                    connection.execute("insert into retainiq.organizations (id, name, kind) values (%s, 'Test fixture', %s)", (org, kind))
                with connection.cursor() as cursor:
                    cursor.executemany(
                        "insert into retainiq.organization_memberships (organization_id, user_id, role) values (%s,%s,%s)",
                        [(DEMO, ANALYST, "analyst"), (OTHER, ANALYST, "analyst"),
                         (PRIVATE, ANALYST, "analyst"), (PRIVATE, OWNER, "owner"), (DEMO, VIEWER, "viewer")],
                    )
                    cursor.executemany(
                        "insert into retainiq_private.import_operators values (%s,%s,%s)",
                        [(role, org, ANALYST) for org in (DEMO, OTHER, PRIVATE)],
                    )
                connection.execute("""
                    insert into retainiq.customers (organization_id, source, source_customer_key)
                    values (%s, 'test-only', 'private-fixture-id')
                """, (PRIVATE,))
            yield db_dsn, operator_dsn
        finally:
            setup.execute(sql.SQL("drop database {} with (force)").format(sql.Identifier(db)))
            setup.execute(sql.SQL("drop role if exists {}").format(sql.Identifier(role)))


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    raw = write_fixture(tmp_path / "fixture.csv", [
        fixture_row("0001-AAAAA", MonthlyCharges="20.00"),
        fixture_row("0002-AAAAA", Churn="Yes", MonthlyCharges="50.00"),
        fixture_row("0003-AAAAA", Churn="Yes", MonthlyCharges="50.00"),
        fixture_row("0004-AAAAA", MonthlyCharges="80.00"),
    ])
    pin_fixture(raw, monkeypatch)
    path = tmp_path / "data"
    pipeline.acquire(path, raw)
    pipeline.prepare(path)
    return path


def test_concurrent_idempotent_import_and_powerbi_export(postgres, prepared):
    admin, operator = postgres
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: database.load(operator, prepared, DEMO), range(2)))
    assert sorted(result["status"] for result in results) == ["already_imported", "imported"]
    assert results[0]["import_id"] == results[1]["import_id"]
    import_id = UUID(results[0]["import_id"])

    with psycopg.connect(admin) as connection:
        for table in ("customers", "customer_feature_snapshots", "observed_churn_outcomes"):
            table_sql = sql.Identifier("retainiq", table)
            assert connection.execute(
                sql.SQL("select count(*) from {} where organization_id = %s").format(table_sql), (DEMO,),
            ).fetchone() == (4,)
        assert connection.execute("select count(*) from retainiq.audit_logs where organization_id = %s", (DEMO,)).fetchone() == (1,)
        assert connection.execute("""
            select count(*) from retainiq.customer_feature_snapshots
            where organization_id = %s and (feature_as_of is not null or currency_code is not null)
        """, (DEMO,)).fetchone() == (0,)
    manifest = database.export(operator, prepared, import_id)
    assert manifest["classification"] == "demo_benchmark"
    assert len(manifest["sha256_by_file"]) == 5
    with (Path(manifest["directory"]) / "prediction_fact.csv").open(encoding="utf-8") as handle:
        assert list(csv.DictReader(handle)) == []
    with (Path(manifest["directory"]) / "observed_churn.csv").open(encoding="utf-8") as handle:
        assert sum(row["observed_churn"] == "t" and not row["observed_at"] for row in csv.DictReader(handle)) == 2


def test_rollback_on_invalid_copy(postgres, prepared):
    admin, operator = postgres
    processed = prepared / "processed" / pipeline.DATASET / "customers.csv"
    processed.write_bytes(processed.read_bytes().replace(b",20.00,", b",bad,"))
    quality_path = prepared / "reports" / pipeline.DATASET / "quality.json"
    quality = json.loads(quality_path.read_text(encoding="utf-8"))
    quality["processed_sha256"] = pipeline.sha256(processed)
    pipeline.write_json(quality_path, quality)
    with pytest.raises(InvalidTextRepresentation):
        database.load(operator, prepared, OTHER)
    with psycopg.connect(admin) as connection:
        assert connection.execute(
            "select count(*) from retainiq.dataset_imports where organization_id = %s", (OTHER,),
        ).fetchone() == (0,)


def test_tenant_security_and_anonymous_access(postgres, prepared):
    admin, operator = postgres
    import_id = UUID(database.load(operator, prepared, DEMO)["import_id"])
    with pytest.raises(pipeline.DatasetError, match="lacks active"):
        database.load(operator, prepared, PRIVATE)
    with psycopg.connect(operator) as connection:
        assert connection.execute("select count(*) from retainiq.customers where organization_id = %s", (PRIVATE,)).fetchone() == (0,)
        with pytest.raises(InsufficientPrivilege), connection.transaction():
            connection.execute("insert into retainiq.customers (organization_id,source,source_customer_key) values (%s,'test-only','bad')", (PRIVATE,))

    with psycopg.connect(admin) as connection:
        connection.execute("set local role authenticated")
        connection.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(VIEWER),))
        assert connection.execute("select count(*) from retainiq.customers").fetchone() == (4,)
        assert connection.execute("select count(*) from retainiq.analytics_customer_snapshot").fetchone() == (4,)
        assert connection.execute("select count(*) from retainiq.audit_logs").fetchone() == (0,)
        with pytest.raises(InsufficientPrivilege), connection.transaction():
            connection.execute("update retainiq.customers set source = 'bad'")
        connection.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(OWNER),))
        assert connection.execute("select count(*) from retainiq.customers").fetchone() == (1,)
        assert connection.execute("select count(*) from retainiq.analytics_customer_snapshot").fetchone() == (0,)
        connection.execute("set local role anon")
        with pytest.raises(InsufficientPrivilege), connection.transaction():
            connection.execute("select * from retainiq.analytics_customer_snapshot")
    update_membership = """
        update retainiq.organization_memberships set active = %s
        where (organization_id, user_id) = (%s, %s)
    """
    with psycopg.connect(admin, autocommit=True) as connection:
        connection.execute(update_membership, (False, DEMO, ANALYST))
        try:
            with pytest.raises(pipeline.DatasetError, match="unavailable"):
                database.export(operator, prepared, import_id)
        finally:
            connection.execute(update_membership, (True, DEMO, ANALYST))


def test_check_constraints_and_cross_tenant_foreign_keys(postgres):
    admin, _ = postgres
    with psycopg.connect(admin) as connection, pytest.raises(CheckViolation):
        connection.execute("insert into retainiq.organizations (name,kind) values ('Test fixture','unknown')")
    with psycopg.connect(admin) as connection:
        campaign = connection.execute(
            "insert into retainiq.retention_campaigns (organization_id,name) values (%s,'Test fixture') returning id",
            (DEMO,),
        ).fetchone()[0]
        private_customer = connection.execute(
            "select id from retainiq.customers where organization_id=%s", (PRIVATE,),
        ).fetchone()[0]
        with pytest.raises(ForeignKeyViolation), connection.transaction():
            connection.execute(
                "insert into retainiq.retention_interventions (organization_id,campaign_id,customer_id) values (%s,%s,%s)",
                (DEMO,campaign,private_customer),
            )
        connection.rollback()


def test_sql_collection_matches_source_grain_and_charge_ties(postgres, prepared):
    admin, operator = postgres
    import_id = UUID(database.load(operator, prepared, DEMO)["import_id"])
    with psycopg.connect(admin) as connection:
        connection.execute("set local role authenticated")
        connection.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(VIEWER),))
        outputs = {}
        for query_file in sorted((ROOT / "analytics/sql").glob("*.sql")):
            command = query_file.read_text(encoding="utf-8").replace(":'import_id'", sql.Literal(import_id).as_string(connection))
            cursor = connection.execute(command)
            output = []
            while True:
                output.append(cursor.fetchall())
                if not cursor.nextset():
                    break
            outputs[query_file.name] = output
        count, active, churned, unknown, proportion = outputs["01_portfolio.sql"][0][0]
        assert (count, active, churned, unknown, proportion) == (4, 2, 2, 0, .5)
        finance = outputs["01_portfolio.sql"][1][0]
        assert (finance[0], finance[1], finance[2], finance[4]) == (None, 4, 50, 100)
        ranks = outputs["03_service_and_value.sql"][1]
        assert [row[4] for row in ranks] == [1, 2, 2, 3]
        assert [row[5] for row in ranks] == [True, False, False, False]
