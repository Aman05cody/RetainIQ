"""Real PostgreSQL, using only the synthetic dataset from the Phase 2 test fixture."""

import pytest

psycopg = pytest.importorskip("psycopg")
pd = pytest.importorskip("pandas")
from psycopg.errors import ForeignKeyViolation

from retainiq.data import database, pipeline
from test_data_database import DEMO, OTHER, OWNER, VIEWER, postgres, prepared

try:
    from analytics.bi.database import publish
except ImportError:
    pytest.skip("BI database integration uses the repository-root invocation.", allow_module_level=True)


def test_bi_idempotency_tenant_scope_and_snapshot_fk(postgres, prepared):
    admin, operator = postgres
    import_id = database.load(operator, prepared, DEMO)["import_id"]
    alt_id = database.load(operator, prepared, OTHER)["import_id"]
    phase2 = pipeline.prepare(prepared)
    frame = pd.DataFrame({"source_row":[1,2,3,4],"customer_ref":[f"{i:024x}" for i in range(1,5)],
                          "segment_id":["S01"]*4,"propensity":[.1,.2,.3,.4],"risk_category":["low"]*4,
                          "value_tier":["standard"]*4,"quadrant":["low_value_low_risk"]*4,
                          "priority_rank":[4,3,2,1],"contract":["Month-to-month"]*4,
                          "observed_churn":[False,True,True,False],"monthly_charges":[20.,50.,50.,80.]})
    frame["exposure_proxy"]=frame["propensity"]*frame["monthly_charges"]
    args=(operator,import_id,"a"*64,{"source_sha256":phase2["sha256"],"processed_sha256":phase2["processed_sha256"]},
          "b"*16,"c"*16,[{"segment_id":"S01","segment_name":"Synthetic"}],frame,{})
    first=publish(*args)
    again=publish(*args)
    assert first["inserted"] and not again["inserted"] and first["run_id"]==again["run_id"]
    assert first["rollup_count"]==6
    newer=publish(*args[:2],"d"*64,*args[3:])
    assert newer["inserted"] and newer["run_id"]!=first["run_id"]
    with psycopg.connect(admin) as connection:
        cross_snapshot=connection.execute("select id from retainiq.customer_feature_snapshots where import_id=%s limit 1",(alt_id,)).fetchone()[0]
        with pytest.raises(ForeignKeyViolation),connection.transaction():
            connection.execute("""
                insert into retainiq.bi_benchmark_scores values (%s,%s,%s,%s,'S01',%s,.1,'low','low','low_value_low_risk',5)
            """,(DEMO,first["run_id"],import_id,cross_snapshot,"f"*24))
        connection.execute("set local role authenticated")
        connection.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(VIEWER),))
        latest=connection.execute("select id from retainiq.bi_latest_runs").fetchone()[0]
        assert str(latest)==newer["run_id"]
        assert connection.execute("select count(*) from retainiq.bi_benchmark_customer where run_id=%s",
                                  (latest,)).fetchone()==(4,)
        connection.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(OWNER),))
        assert connection.execute("select count(*) from retainiq.bi_benchmark_customer").fetchone()==(0,)
