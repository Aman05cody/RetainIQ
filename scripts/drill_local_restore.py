"""Run a PostgreSQL dump and restore on two new, throwaway local databases."""

import argparse
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from retainiq.repositories.store import set_subject

ROOT = Path(__file__).resolve().parents[1]


def run(binaries, admin):
    details = conninfo_to_dict(admin)
    if details.get("host") not in {"127.0.0.1", "::1", "localhost"} or not details.get("dbname"):
        raise ValueError("Use the named local PostgreSQL test administrator connection.")
    fixture_owner, fixture_other, org = uuid4(), uuid4(), uuid4()
    suffix = uuid4().hex[:10]
    sources = [f"rq9_backup_{suffix}", f"rq9_restore_{suffix}"]
    credentials = {
        "PGHOST": details["host"],
        "PGPORT": details.get("port", "5432"),
        "PGUSER": details.get("user", ""),
        "PGPASSWORD": details.get("password", ""),
    }
    created = []
    with psycopg.connect(admin, autocommit=True) as operator, TemporaryDirectory(prefix="retainiq-restore-") as scratch:
        try:
            for db_name in sources:
                operator.execute(sql.SQL("create database {}").format(sql.Identifier(db_name)))
                created.append(db_name)
            with psycopg.connect(make_conninfo(admin, dbname=sources[0]), autocommit=True) as source:
                source.execute((ROOT / "supabase/local/bootstrap.sql").read_text())
                for migration in sorted((ROOT / "supabase/migrations").glob("*.sql")):
                    source.execute(migration.read_text())
                for user in (fixture_owner, fixture_other):
                    source.execute("insert into auth.users (id) values (%s)", (user,))
                    source.execute("insert into retainiq.user_profiles (user_id) values (%s)", (user,))
                source.execute("insert into retainiq.organizations (id,name) values (%s,%s)", (org, "Restore test fixture"))
                source.execute(
                    "insert into retainiq.organization_memberships (organization_id,user_id,role) values (%s,%s,'owner')",
                    (org, fixture_owner),
                )
            archive = Path(scratch) / "fixture.dump"
            for tool, arguments in (
                ("pg_dump", ["--format=custom", "--file", archive, "--dbname", sources[0]]),
                ("pg_restore", ["--exit-on-error", "--dbname", sources[1], archive]),
            ):
                binary = binaries / (tool + (".exe" if os.name == "nt" else ""))
                subprocess.run([binary, *arguments], check=True, timeout=90, env={**os.environ, **credentials})
            for actor, expected in [(fixture_owner, 1), (fixture_other, 0)]:
                with psycopg.connect(make_conninfo(admin, dbname=sources[1])) as restored:
                    set_subject(restored, actor)
                    observed = restored.execute(
                        "select count(*) from retainiq.organizations where id=%s", (org,),
                    ).fetchone()[0]
                    if observed != expected:
                        raise ValueError("The restored fixture did not preserve tenant visibility.")
            print(f"Restored a {archive.stat().st_size}-byte fixture dump. Owner visibility and outsider denial passed.")
        finally:
            for db_name in reversed(created):
                operator.execute(sql.SQL("drop database {} with(force)").format(sql.Identifier(db_name)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-bin", required=True, type=Path)
    args = parser.parse_args()
    run(args.pg_bin, os.environ["RETAINIQ_TEST_ADMIN_DSN"])
