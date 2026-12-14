"""Phase 6 API integration. Customers are clearly synthetic test fixtures."""

import json
import os
import secrets
import time
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from retainiq.core.config import Settings
from retainiq.main import create_app


def test_degraded_readiness_and_contract():
    with TestClient(
        create_app(
            Settings(
                _env_file=None, app_env="test", request_bytes=1024, rate_per_minute=3
            )
        )
    ) as c:
        assert c.get("/api/v1/health/live").status_code == 200
        assert c.get("/api/v1/health/ready").json()["checks"]["model"] == "unavailable"
        assert c.get("/api/v1/health/ready").status_code == 503
        assert c.get("/api/v1/customers").status_code == 401
        assert (
            c.post(
                "/api/v1/datasets/validate",
                content=b"a" * 2048,
                headers={"content-type": "text/csv"},
            ).status_code
            == 413
        )
        assert (
            c.post(
                "/api/v1/datasets/validate",
                content=iter([b"a" * 600, b"b" * 600]),
                headers={"content-type": "text/csv"},
            ).status_code
            == 413
        )
        assert c.get("/api/v1/demo/customers").status_code == 503
        assert c.post("/api/v1/demo/datasets/import", content=b"x").status_code == 404
        c.get("/api/v1/customers")
        assert c.get("/api/v1/customers").status_code == 429
        schema = c.get("/openapi.json").json()
        assert "HTTPBearer" in schema["components"]["securitySchemes"]
        assert "/api/v1/demo/reports/generate" not in schema["paths"]


def test_export_formula_cells():
    from retainiq.services.exports import spreadsheet_cell

    assert spreadsheet_cell(" =1+1").startswith("'")
    assert spreadsheet_cell(chr(9) + "@cmd").startswith("'")
    assert spreadsheet_cell(-2) == -2


def test_jwt_signature_and_claims(monkeypatch):
    import jwt
    from cryptography.hazmat.primitives.asymmetric import ec
    from retainiq.api.errors import ApiError
    from retainiq.dependencies.auth import SupabaseTokens

    key = ec.generate_private_key(ec.SECP256R1())
    public = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(key.public_key()))
    public.update(kid="synthetic", alg="ES256")
    verifier = SupabaseTokens(
        Settings(_env_file=None, app_env="test", supabase_url="http://127.0.0.1:8888")
    )
    monkeypatch.setattr(verifier.jwks, "fetch_data", lambda: {"keys": [public]})
    actor = uuid4()
    claims = {
        "sub": str(actor),
        "aud": "authenticated",
        "role": "authenticated",
        "iss": verifier.issuer,
        "iat": int(time.time()) - 2,
        "exp": int(time.time()) + 120,
    }

    def encoded(overrides=None, signing=key):
        return jwt.encode(
            {**claims, **(overrides or {})},
            signing,
            algorithm="ES256",
            headers={"kid": "synthetic"},
        )

    assert verifier.verify(encoded()) == actor
    for bad in (
        encoded({"exp": 1}),
        encoded({"aud": "other"}),
        encoded({"iss": "https://example.invalid"}),
        encoded({"role": "service_role"}),
        encoded(signing=ec.generate_private_key(ec.SECP256R1())),
    ):
        with pytest.raises(ApiError) as raised:
            verifier.verify(bad)
        assert raised.value.status == 401


@pytest.fixture
def live(monkeypatch):
    if not os.environ.get("RETAINIQ_TEST_ADMIN_DSN"):
        pytest.skip("Set the local PostgreSQL admin DSN for live API tests.")
    import jwt
    import psycopg
    from cryptography.hazmat.primitives.asymmetric import ec
    from psycopg import sql
    from psycopg.conninfo import conninfo_to_dict, make_conninfo

    admin = os.environ["RETAINIQ_TEST_ADMIN_DSN"]
    assert conninfo_to_dict(admin)["host"] in {"127.0.0.1", "localhost", "::1"}
    path = Path(__file__).resolve().parents[2]
    if not (path / "artifacts/retainiq-ml/4fd18808f1e672d0").exists():
        pytest.skip("Provide the trusted Phase 4 model artifact.")
    suffix = uuid4().hex[:10]
    db, login, worker = ("p6db" + suffix, "p6api" + suffix, "p6worker" + suffix)
    test_dsn = make_conninfo(admin, dbname=db)
    password = secrets.token_hex(24)
    org, other, owner, viewer, stranger = (uuid4() for _ in range(5))
    with psycopg.connect(admin, autocommit=True) as connection:
        connection.execute(sql.SQL("create database {}").format(sql.Identifier(db)))
        try:
            with psycopg.connect(test_dsn, autocommit=True) as apply:
                apply.execute((path / "supabase/local/bootstrap.sql").read_text())
                for migration in sorted((path / "supabase/migrations").glob("*.sql")):
                    apply.execute(migration.read_text())
                for user, extra in ((login, ""), (worker, ",retainiq_job_worker")):
                    apply.execute(
                        sql.SQL(
                            "create role {} login noinherit in role authenticated{} password {}"
                        ).format(
                            sql.Identifier(user), sql.SQL(extra), sql.Literal(password)
                        )
                    )
                for actor in (owner, viewer, stranger):
                    apply.execute("insert into auth.users(id) values(%s)", (actor,))
                    apply.execute(
                        "insert into retainiq.user_profiles(user_id) values(%s)",
                        (actor,),
                    )
                for org_id in (org, other):
                    apply.execute(
                        "insert into retainiq.organizations(id,name,kind) values(%s,'Synthetic API fixture','private')",
                        (org_id,),
                    )
                with apply.cursor() as cursor:
                    cursor.executemany(
                        "insert into retainiq.organization_memberships(organization_id,user_id,role) values(%s,%s,%s)",
                        [
                            (org, owner, "owner"),
                            (org, viewer, "viewer"),
                            (other, stranger, "owner"),
                        ],
                    )
            settings = Settings(
                _env_file=None,
                app_env="test",
                supabase_url="http://127.0.0.1:8888",
                api_database_url=SecretStr(
                    make_conninfo(test_dsn, user=login, password=password)
                ),
                worker_database_url=SecretStr(
                    make_conninfo(test_dsn, user=worker, password=password)
                ),
                model_version="4fd18808f1e672d0",
                segmentation_version="e598080f5b3b8fa7",
                rate_per_minute=2000,
            )
            app = create_app(settings)
            key = ec.generate_private_key(ec.SECP256R1())
            public = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(key.public_key()))
            public.update(kid="api-test", alg="ES256")
            monkeypatch.setattr(
                app.state.tokens.jwks, "fetch_data", lambda: {"keys": [public]}
            )

            def headers(actor=owner, scope=org, expires_in=600, **more):
                token = jwt.encode(
                    {
                        "sub": str(actor),
                        "aud": "authenticated",
                        "iss": app.state.tokens.issuer,
                        "role": "authenticated",
                        "iat": int(time.time()) - 1,
                        "exp": int(time.time()) + expires_in,
                    },
                    key,
                    algorithm="ES256",
                    headers={"kid": "api-test"},
                )
                return {
                    "Authorization": "Bearer " + token,
                    "X-Organization-ID": str(scope),
                    **more,
                }

            with TestClient(app) as client:
                yield client, headers, viewer, stranger, other, SecretStr(test_dsn)
        finally:
            connection.execute(
                sql.SQL("drop database {} with(force)").format(sql.Identifier(db))
            )
            for role in (login, worker):
                connection.execute(
                    sql.SQL("drop role if exists {}").format(sql.Identifier(role))
                )


def wait_job(c, headers, job_id):
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        result = c.get(f"/api/v1/jobs/{job_id}", headers=headers())
        assert result.status_code == 200, result.text
        row = result.json()
        if row["status"] in {"completed", "failed", "cancelled"}:
            assert row["status"] == "completed", row
            return row
        time.sleep(0.15)
    pytest.fail("Background job did not complete.")


def test_live_platform_end_to_end(live):
    client, h, viewer, stranger, wrong_org, _ = live
    prefix = "/api/v1"
    assert client.get(prefix + "/me", headers=h()).json()["role"] == "owner"
    assert (
        client.get(prefix + "/customers", headers=h(scope=wrong_org)).status_code == 403
    )
    features = {
        "tenure_months": 24,
        "monthly_charges": 62.4,
        "contract": "Month-to-month",
        "internet_service": "DSL",
    }
    body = {"source_key": "Synthetic 001", "features": features}
    assert (
        client.post(prefix + "/customers", json=body, headers=h(viewer)).status_code
        == 403
    )
    response = client.post(prefix + "/customers", json=body, headers=h())
    assert response.status_code == 201, response.text
    ref = response.json()["customer_ref"]
    assert client.post(prefix + "/customers", json=body, headers=h()).status_code == 409
    assert (
        client.get(
            prefix + "/customers/" + ref, headers=h(stranger, wrong_org)
        ).status_code
        == 404
    )
    assert (
        client.patch(
            prefix + "/customers/" + ref, json={"monthly_charges": 65.0}, headers=h()
        ).status_code
        == 200
    )
    assert (
        len(
            client.get(
                prefix + "/customers?limit=1&search=Synthetic&min_tenure=4", headers=h()
            ).json()["items"]
        )
        == 1
    )
    assert (
        client.get(prefix + "/customers?min_tenure=50", headers=h()).json()["items"]
        == []
    )
    assert (
        client.get(
            prefix + "/customers?min_tenure=50&max_tenure=10", headers=h()
        ).status_code
        == 422
    )
    raw = client.post(
        prefix + "/predictions/single", json={"features": features}, headers=h()
    )
    assert raw.status_code == 200 and 0 < raw.json()["churn_probability"] < 1
    assert raw.json()["prediction_horizon_days"] is None
    single = client.post(
        prefix + f"/customers/{ref}/predict?explain=true",
        headers=h(**{"Idempotency-Key": "score-test"}),
    )
    assert single.status_code == 200, single.text
    output = single.json()
    replay = client.post(
        prefix + f"/customers/{ref}/predict?explain=true",
        headers=h(**{"Idempotency-Key": "score-test"}),
    )
    assert replay.json()["prediction_id"] == output["prediction_id"]
    endpoint = prefix + "/predictions/" + output["prediction_id"]
    assert client.get(endpoint, headers=h(stranger, wrong_org)).status_code == 404
    direct = client.get(endpoint, headers=h())
    assert direct.status_code == 200, direct.text
    assert direct.json()["customer_id"] == ref
    why = client.get(endpoint + "/explanation", headers=h()).json()
    assert why["baseline"] + sum(why["all_contributions"].values()) == pytest.approx(
        why["raw_output"]
    )
    batch = client.post(
        prefix + "/predictions/batch",
        json={"customer_refs": [ref, str(uuid4())]},
        headers=h(),
    )
    assert batch.json()["items"][1]["error"]["code"] == "customer_not_found"
    job = client.post(
        prefix + "/predictions/batch",
        json={"customer_refs": [ref], "persist": True},
        headers=h(**{"Idempotency-Key": "batch-job"}),
    )
    assert job.status_code == 202, job.text
    job_id = job.json()["id"]
    assert client.get(prefix + "/jobs/" + job_id, headers=h(viewer)).status_code == 404
    assert wait_job(client, h, job_id)["result"]["count"] == 1
    profile = client.get(prefix + "/customers/" + ref + "/360", headers=h())
    assert profile.status_code == 200, profile.text
    assert profile.json()["customer"]["propensity"] is not None
    assert profile.json()["latest_prediction"]["prediction_id"]
    segment = profile.json()["customer"]["segment_id"]
    assert (
        client.get(prefix + f"/segments/{segment}/customers", headers=h()).json()[
            "items"
        ][0]["customer_ref"]
        == ref
    )
    projected = client.post(prefix + "/segments/assign", json=features, headers=h())
    assert projected.status_code == 200, projected.text
    assert client.get(prefix + "/admin/metrics", headers=h(viewer)).status_code == 403
    assert (
        client.get(prefix + "/admin/metrics", headers=h()).json()["inference_count"]
        >= 1
    )
    assert (
        client.get(prefix + "/segments/not-a-segment", headers=h()).status_code == 422
    )
    assert (
        client.get(
            prefix + "/intelligence-map?points=1&min_tenure=50", headers=h()
        ).json()["total"]
        == 0
    )
    assert (
        client.get(
            prefix + "/retention/priorities?limit=1&mode=capacity&capacity=1",
            headers=h(),
        ).status_code
        == 200
    )
    assert (
        client.get(
            prefix + "/retention/recommendations?limit=1", headers=h()
        ).status_code
        == 200
    )
    points = client.get(prefix + "/intelligence-map?points=1", headers=h())
    assert points.status_code == 200 and points.json()["total"] == 1
    what_if = client.post(
        prefix + "/simulations/what-if",
        json={"customer_ref": ref, "changes": {"contract": "Two year"}},
        headers=h(),
    )
    assert what_if.status_code == 200, what_if.text
    assert what_if.json()["modified_exposure_proxy"] >= 0
    assert (
        client.get(prefix + "/analytics/overview", headers=h()).json()["metrics"][
            "charges_total"
        ]
        == 65.0
    )
    assert (
        client.post(
            prefix + "/retention/optimize",
            json={"budget": 0, "capacity": 0},
            headers=h(),
        ).json()["metrics"]["selected"]
        == 0
    )
    bundle = client.get(prefix + "/analytics/workspace-overview", headers=h())
    assert bundle.status_code == 200
    panels = bundle.json()
    assert set(panels) == {"overview", "contracts", "segments", "exposure-by-segment", "risk-value-matrix", "priority"}
    assert len({panel["import_id"] for panel in panels.values()}) == 1
    assert panels["overview"]["metrics"]["charges_total"] == 65.0
    assert client.get(prefix + "/analytics/workspace-overview", headers=h(stranger)).status_code == 403
    report = client.post(
        prefix + "/reports/generate",
        json={"kind": "customers", "format": "csv"},
        headers=h(**{"Idempotency-Key": "report-job"}),
    )
    report_id = wait_job(client, h, report.json()["id"])["result"]["report_id"]
    link = prefix + f"/reports/{report_id}/download"
    assert client.get(link, headers=h(stranger, wrong_org)).status_code == 404
    download = client.get(link, headers=h())
    assert (
        download.status_code == 200
        and "attachment" in download.headers["content-disposition"]
    )
    assert ref in download.text
    assert client.delete(prefix + "/customers/" + ref, headers=h()).status_code == 204
    assert client.get(prefix + "/customers/" + ref, headers=h()).status_code == 404


def test_monitoring_is_scoped_and_reports_insufficient_data(live):
    client, headers, viewer, stranger, other, _ = live
    path = "/api/v1/models/current/monitoring"
    assert client.get(path).status_code == 401
    private = client.get(path, headers=headers(actor=viewer))
    assert private.status_code == 200, private.text
    before = private.json()
    assert before["artifact_available"] is True
    assert before["reference"] == "frozen_benchmark_training_partition"
    assert all(row["score"] is None for row in before["feature_drift"].values())
    assert before["performance"] == "unavailable_without_matured_prospective_outcomes"
    body = {"features": {"tenure_months": 24, "monthly_charges": 65}}
    response = client.post("/api/v1/predictions/single", headers=headers(), json=body)
    assert response.status_code == 200, response.text
    assert client.get(path, headers=headers()).json()["inference_activity"]["requests"] == 1
    outsider = client.get(path, headers=headers(actor=stranger, scope=other))
    assert outsider.json()["inference_activity"]["requests"] == 0



def test_private_csv_idempotency_and_reports(live):
    import csv
    import io
    from retainiq.data.pipeline import SOURCE_FIELDS
    from test_data_pipeline import fixture_row

    client, h, viewer, stranger, wrong_org, _ = live
    prefix = "/api/v1"
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(SOURCE_FIELDS)
    writer.writerow(fixture_row("0001-AAAAA"))
    writer.writerow(fixture_row("0002-AAAAA", Churn="Yes"))
    raw = stream.getvalue().encode()
    head = {"Content-Type": "text/csv", "Idempotency-Key": "import-synthetic"}
    assert (
        client.post(
            prefix + "/datasets/validate", content=raw, headers=h(viewer, **head)
        ).status_code
        == 403
    )
    assert (
        client.post(
            prefix + "/datasets/validate", content=b"bad", headers=h(**head)
        ).status_code
        == 422
    )
    preview = client.post(prefix + "/datasets/validate", content=raw, headers=h(**head))
    assert preview.status_code == 200 and preview.json()["accepted_rows"] == 2, (
        preview.text
    )
    started = time.perf_counter()
    first = client.post(prefix + "/datasets/import", content=raw, headers=h(**head))
    assert first.status_code == 202, first.text
    result = wait_job(client, h, first.json()["id"])["result"]
    if timing := os.environ.get("RETAINIQ_IMPORT_TIMING_OUTPUT"):
        Path(timing).write_text(
            json.dumps(
                {
                    "rows": 2,
                    "samples": 1,
                    "submit_to_observed_complete_ms": round(
                        (time.perf_counter() - started) * 1000, 2
                    ),
                    "poll_interval_ms": 150,
                }
            ),
            encoding="utf-8",
        )
    dataset = result["dataset_id"]
    org = h()["X-Organization-ID"]
    preference = prefix + f"/account/workspaces/{org}/dataset-preference"
    assert client.patch(preference, headers=h(), json={"preferred_import_id": dataset}).status_code == 204
    assert client.get(preference, headers=h(viewer)).json() == {"preferred_import_id": dataset}
    assert client.patch(preference, headers=h(viewer), json={"preferred_import_id": None}).status_code == 403
    other_preference = prefix + f"/account/workspaces/{wrong_org}/dataset-preference"
    assert client.patch(other_preference, headers=h(stranger, wrong_org), json={"preferred_import_id": dataset}).status_code == 403

    repeat = client.post(prefix + "/datasets/import", content=raw, headers=h(**head))
    assert repeat.json()["id"] == first.json()["id"]
    assert (
        client.get(prefix + f"/datasets/{dataset}/quality", headers=h()).json()[
            "accepted_rows"
        ]
        == 2
    )
    assert (
        client.get(
            prefix + f"/datasets/{dataset}", headers=h(stranger, wrong_org)
        ).status_code
        == 404
    )

    for kind, output_format in (("churn", "csv"), ("analytics", "pdf"), ("model", "pdf")):
        queued = client.post(
            prefix + "/reports/generate", headers=h(**{"Idempotency-Key": "report-" + kind}),
            json={"kind": kind, "format": output_format},
        )
        assert queued.status_code == 202, queued.text
        completed = wait_job(client, h, queued.json()["id"])
        path = prefix + f"/reports/{completed['result']['report_id']}/download"
        assert client.get(path, headers=h(stranger, wrong_org)).status_code == 404
        downloadable = client.get(path, headers=h())
        assert downloadable.status_code == 200
        if output_format == "pdf":
            assert downloadable.headers["content-type"] == "application/pdf"
            assert downloadable.content.startswith(b"%PDF-") and downloadable.content.rstrip().endswith(b"%%EOF")
        else:
            assert "observed_churn_proportion" in downloadable.text
            assert "generated_at_utc" in downloadable.text


def test_worker_reclaims_an_expired_lease(live):
    import psycopg

    client, h, _, _, _, dsn = live
    # The fixture owner is used only to arrange a deterministic prior-worker crash.
    app = client.app
    with psycopg.connect(dsn.get_secret_value()) as connection:
        row = connection.execute(
            """
            insert into retainiq.api_jobs(organization_id,actor,kind,status,idempotency_key,
              fingerprint,payload,attempts,lease_until)
            select organization_id,user_id,'report','running','expired-lease','synthetic','{}',1,
              now()-interval '1 second' from retainiq.organization_memberships
            where role='owner' and organization_id=%s returning id
        """,
            (h()["X-Organization-ID"],),
        ).fetchone()
    job = wait_job(client, h, str(row[0]))
    assert job["attempts"] == 2
    assert client.post(f"/api/v1/jobs/{row[0]}/cancel", headers=h()).status_code == 409
    assert app.state.runtime.worker_alive


def test_workspace_bootstrap_invitation_and_permissions(live):
    import psycopg

    client, headers, viewer, stranger, other, dsn = live
    root = "/api/v1/account"
    assert client.get(root + "/workspaces").status_code == 401
    assert client.get(root + "/workspaces", headers=headers(expires_in=-30)).status_code == 401
    owner_headers = headers()
    current = owner_headers["X-Organization-ID"]
    viewer_headers = headers(actor=viewer)
    stranger_headers = headers(actor=stranger, scope=other)
    with psycopg.connect(dsn.get_secret_value()) as db:
        db.execute(
            "update auth.users set email=%s, email_confirmed_at=now() where id=%s",
            ("invited@example.test", stranger),
        )

    created = client.post(root + "/workspaces", headers=owner_headers, json={"name": " Release fixture "})
    assert created.status_code == 201, created.text
    workspace = created.json()["organization_id"]
    listing = client.get(root + "/workspaces", headers=owner_headers).json()
    assert any(x["organization_id"] == workspace and x["role"] == "owner" for x in listing)
    assert all(x["organization_id"] != workspace for x in client.get(root + "/workspaces", headers=viewer_headers).json())
    assert client.patch(root + "/profile", headers=owner_headers, json={"name": "Test owner"}).json() == {"display_name": "Test owner"}
    assert client.patch(root + "/privacy", headers=owner_headers, json={"allow_copilot_history": False}).status_code == 204
    assert client.get("/api/v1/me", headers=owner_headers).json()["allow_copilot_history"] is False
    assert client.get("/api/v1/me", headers=viewer_headers).json()["allow_copilot_history"] is True

    assert client.patch(root + f"/workspaces/{workspace}", headers=viewer_headers, json={"name": "Forbidden"}).status_code == 403
    assert client.patch(root + f"/workspaces/{workspace}", headers=owner_headers, json={"name": "Renamed fixture"}).status_code == 204
    assert client.get(root + f"/workspaces/{current}/members", headers=viewer_headers).status_code == 403
    preferences = root + f"/workspaces/{workspace}/retention-defaults"
    assert client.get(preferences, headers=viewer_headers).status_code == 403
    assert client.patch(preferences, headers=owner_headers, json={"budget": 200, "capacity": 9}).status_code == 204
    assert client.get(preferences, headers=owner_headers).json()["budget"] == 200
    assert client.get(preferences, headers=owner_headers).json()["capacity"] == 9


    issue_url = root + f"/workspaces/{workspace}/invitations"
    invitation = {"email": "invited@example.test", "role": "analyst"}
    assert client.post(issue_url, headers=viewer_headers, json=invitation).status_code == 403
    issued = client.post(issue_url, headers=owner_headers, json=invitation)
    assert issued.status_code == 201, issued.text
    accept = {"token": issued.json()["token"]}
    acceptance = root + "/invitations/accept"
    assert client.post(acceptance, headers=viewer_headers, json=accept).status_code == 403
    joined = client.post(acceptance, headers=stranger_headers, json=accept)
    assert joined.status_code == 200, joined.text
    assert joined.json()["organization_id"] == workspace
    assert client.post(acceptance, headers=stranger_headers, json=accept).status_code == 403

    member_url = root + f"/workspaces/{workspace}/members/{stranger}"
    assert client.patch(member_url, headers=stranger_headers, json={"role": "admin", "active": True}).status_code == 403
    assert client.patch(member_url, headers=owner_headers, json={"role": "viewer", "active": False}).status_code == 204
    assert all(x["organization_id"] != workspace for x in client.get(root + "/workspaces", headers=stranger_headers).json())
    assert client.get("/api/v1/demo/account/workspaces").status_code == 404


def test_stripe_webhook_verification_and_state(live, monkeypatch):
    import hmac
    from hashlib import sha256

    client, headers, viewer, _, _, test_dsn = live
    settings = client.app.state.runtime.settings
    settings.stripe_test_webhook_secret = SecretStr("whsec_fixture_only")
    settings.stripe_test_secret_key = SecretStr("sk_test_fixture_only")
    settings.stripe_test_price_id = "price_fixture"
    settings.stripe_site_origin = "https://retainiq.example.test"
    settings.billing_database_url = test_dsn
    settings.stripe_test_free_batch_limit = 1
    owner = headers()
    workspace = owner["X-Organization-ID"]
    route = "/api/v1/billing/test"
    checkout_request = {}

    def stripe_fixture(path, key, fields, host, job_key):
        assert path == "checkout/sessions" and key.startswith("sk_test_")
        checkout_request.update(fields)
        return "https://" + host + "/fixture"

    monkeypatch.setattr("retainiq.api.v1.billing.provider_session", stripe_fixture)
    assert client.get(route, headers=owner).json()["subscription_entitlement"] is False
    assert client.post(route + "/checkout", headers=headers(actor=viewer)).status_code == 403
    assert client.post(route + "/checkout", headers=owner).status_code == 200
    assert checkout_request["subscription_data[metadata][retainiq_workspace]"] == workspace
    assert checkout_request["subscription_data[metadata][retainiq_mode]"] == "test"
    assert client.post("/api/v1/demo/billing/test/checkout").status_code == 404

    prospects = {"records": [{"tenure_months": 4, "monthly_charges": 30}] * 2}
    denied = client.post("/api/v1/predictions/batch", headers=owner, json=prospects)
    assert denied.status_code == 403, denied.text
    timestamp = int(time.time())

    def emit(ref, state, event_time, kind="updated", live_mode=False, signer=None):
        raw = json.dumps({
            "id": "evt_" + ref, "type": "customer.subscription." + kind,
            "created": event_time, "livemode": live_mode,
            "data": {"object": {"id": "sub_fixture", "customer": "cus_fixture",
                                "metadata": {"retainiq_workspace": workspace, "retainiq_mode": "test"},
                                "status": state}},
        }).encode()
        stamp = signer if signer is not None else timestamp
        sig = hmac.new(b"whsec_fixture_only", str(stamp).encode() + b"." + raw, sha256).hexdigest()
        return client.post(route + "/webhook", content=raw, headers={"Stripe-Signature": f"t={stamp},v1={sig}"})

    assert client.post(route + "/webhook", content=b"{}", headers={"Stripe-Signature": "forged"}).status_code == 400
    assert emit("live", "active", timestamp, live_mode=True).status_code == 400
    assert emit("stale", "active", timestamp, signer=timestamp - 700).status_code == 400
    first = emit("active", "active", timestamp)
    assert first.status_code == 200, first.text
    assert first.json()["new_event"] is True
    assert emit("active", "active", timestamp).json()["new_event"] is False
    assert client.get(route, headers=owner).json()["subscription_entitlement"] is True
    permitted = client.post("/api/v1/predictions/batch", headers=owner, json=prospects)
    assert permitted.status_code == 200, permitted.text
    assert emit("canceled", "canceled", timestamp + 1, kind="deleted").status_code == 200
    assert emit("outoforder", "active", timestamp).status_code == 200
    assert client.get(route, headers=owner).json()["status"] == "canceled"
