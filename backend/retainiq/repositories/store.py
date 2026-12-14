"""Parameterized tenant-scoped repositories for the Phase 6 application."""

import hashlib
import json

from psycopg import sql
from psycopg.types.json import Jsonb

from retainiq.api.errors import ApiError

FEATURES = (
    "tenure_months",
    "monthly_charges",
    "contract",
    "phone_service",
    "multiple_lines",
    "internet_service",
    "online_security",
    "online_backup",
    "device_protection",
    "tech_support",
    "streaming_tv",
    "streaming_movies",
)
SORT = {
    "id": "id",
    "tenure": "tenure_months",
    "charges": "monthly_charges",
    "risk": "propensity",
    "priority": "priority_rank",
}


def fingerprint(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, default=str).encode()
    ).hexdigest()


def set_subject(connection, actor):
    connection.execute("set local role authenticated")
    connection.execute("set local statement_timeout = '20s'")
    connection.execute("set local lock_timeout = '3s'")
    connection.execute("set local time zone 'UTC'")
    connection.execute(
        "select set_config('request.jwt.claim.sub',%s,true)", (str(actor),)
    )
    connection.execute(
        "select set_config('request.jwt.claims',%s,true)",
        (json.dumps({"sub": str(actor), "role": "authenticated"}),),
    )


def checked(row, code="not_found"):
    if row is None:
        raise ApiError(404, code, "The requested resource was not found.")
    return row


def records(cursor):
    return cursor.fetchall()


class Store:
    def __init__(self, connection, org, settings):
        self.connection, self.org, self.settings = connection, org, settings

    def membership(self, actor):
        return self.connection.execute(
            """
            select o.id as organization_id,o.kind,o.name,m.role,u.display_name,u.allow_copilot_history
            from retainiq.organization_memberships m
            join retainiq.organizations o on o.id=m.organization_id
            join retainiq.user_profiles u on u.user_id=m.user_id
            where m.organization_id=%s and m.user_id=%s and m.active
        """,
            (self.org, actor),
        ).fetchone()

    def audit(self, action, actor, details):
        self.connection.execute(
            """
            insert into retainiq.audit_logs(organization_id,action,details) values(%s,%s,%s)
        """,
            (self.org, action, Jsonb({"actor": str(actor), **details})),
        )

    def cohort(self, demo=False, required=False, import_id=None):
        if demo:
            row = self.connection.execute(
                """
                select r.id as run_id,r.import_id,r.segmentation_version,v.version as model_version,
                       r.config,d.source_sha256
                from retainiq.bi_runs r join retainiq.model_versions v
                  on (r.organization_id,r.model_version_id)=(v.organization_id,v.id)
                join retainiq.dataset_imports d on (r.organization_id,r.import_id)=(d.organization_id,d.id)
                where r.organization_id=%s and r.id=%s and v.version=%s and r.segmentation_version=%s
                  and d.dataset='ibm-telco-churn' and (%s::uuid is null or d.id=%s)
            """,
                (
                    self.org,
                    self.settings.demo_run_id,
                    self.settings.model_version,
                    self.settings.segmentation_version,
                    import_id,
                    import_id,
                ),
            ).fetchone()
        else:
            row = self.connection.execute(
                """
                select null::uuid as run_id,d.id as import_id,null::text as segmentation_version,
                       %s::text as model_version,null::jsonb as config,d.source_sha256
                from retainiq.dataset_imports d where d.organization_id=%s and (%s::uuid is null or d.id=%s)
                order by d.created_at desc,d.id desc limit 1
            """,
                (self.settings.model_version, self.org, import_id, import_id),
            ).fetchone()
        if required and not row:
            raise ApiError(
                404,
                "dataset_unavailable",
                "No supported import is available in this workspace.",
            )
        return row

    def customers(
        self, filters, *, demo=False, customer=None, analysis=False, references=None, sample_limit=None
    ):
        cohort = self.cohort(demo, required=False, import_id=filters.import_id)
        if not cohort and filters.import_id:
            raise ApiError(404, "dataset_unavailable", "The import is unavailable.")
        params = {
            "org": self.org,
            "imp": cohort["import_id"] if cohort else None,
            "run": cohort["run_id"] if cohort else None,
            "version": self.settings.model_version,
            "demo": demo,
            "include_manual": filters.import_id is None,
            "customer": customer,
            "take": filters.limit + 1,
            "offset": filters.offset,
        }
        where = []
        if customer is not None:
            where.append(sql.SQL("customer_ref=%(customer)s or id::text=%(customer)s"))
        if references is not None:
            where.append(
                sql.SQL("(customer_ref=any(%(refs)s) or id::text=any(%(refs)s))")
            )
            params["refs"] = references
        for field in (
            "risk_category",
            "segment_id",
            "contract",
            "value_tier",
            "internet_service",
        ):
            value = getattr(filters, field)
            if value:
                where.append(
                    sql.SQL("{} = {}").format(
                        sql.Identifier(field), sql.Placeholder(field)
                    )
                )
                params[field] = value
        for field, column, op in (
            ("min_tenure", "tenure_months", ">="),
            ("max_tenure", "tenure_months", "<="),
            ("min_charge", "monthly_charges", ">="),
            ("max_charge", "monthly_charges", "<="),
        ):
            value = getattr(filters, field)
            if value is not None:
                where.append(
                    sql.SQL("{} {} {}").format(
                        sql.Identifier(column), sql.SQL(op), sql.Placeholder(field)
                    )
                )
                params[field] = value
        if filters.search:
            params["search"] = f"%{filters.search}%"
            # Public benchmark search never examines the original source key.
            where.append(
                sql.SQL(
                    "(customer_ref ilike %(search)s or (not %(demo)s and source_key ilike %(search)s))"
                )
            )
        join_features = sql.SQL(", ").join(
            sql.SQL("s.{}").format(sql.Identifier(col)) for col in FEATURES
        )
        api_features = sql.SQL(", ").join(
            sql.SQL("(p.features->>{})::numeric as {}").format(
                sql.Literal(col), sql.Identifier(col)
            )
            if col in ("tenure_months", "monthly_charges")
            else sql.SQL("p.features->>{} as {}").format(
                sql.Literal(col), sql.Identifier(col)
            )
            for col in FEATURES
        )
        # Predicates and order identifiers are generated solely from fixed fields.
        statement = sql.SQL("""
          with scoped as (
            select c.id,c.source_customer_key as source_key,coalesce(b.customer_ref,c.id::text) as customer_ref,
                s.import_id,s.id as snapshot_id,s.created_at as updated_at,
                {join_features},s.total_charges,s.currency_code,o.observed_churn,
                coalesce(b.propensity,(recent.payload->>'churn_probability')::numeric) as propensity,
                coalesce(b.risk_category,recent.payload->>'risk_category') as risk_category,
                b.segment_id,sg.segment_name,b.value_tier,b.priority_rank,b.quadrant,recent.id as prediction_id,
                coalesce(b.propensity,(recent.payload->>'churn_probability')::numeric)*s.monthly_charges as exposure_proxy
            from retainiq.customer_feature_snapshots s
            join retainiq.customers c on (s.organization_id,s.customer_id)=(c.organization_id,c.id)
            left join retainiq.observed_churn_outcomes o
              on (s.organization_id,s.id)=(o.organization_id,o.feature_snapshot_id)
            left join retainiq.bi_benchmark_scores b
              on (s.organization_id,s.id)=(b.organization_id,b.feature_snapshot_id) and b.run_id=%(run)s
            left join retainiq.bi_segments sg on (b.organization_id,b.run_id,b.segment_id)=(sg.organization_id,sg.run_id,sg.segment_id)
            left join lateral (
                select p.id,p.payload from retainiq.api_predictions p
                where p.organization_id=s.organization_id and p.customer_id=s.customer_id
                  and p.snapshot_id=s.id and p.model_version=%(version)s and not %(demo)s
                order by p.created_at desc,p.id desc limit 1
            ) recent on true
            where s.organization_id=%(org)s and s.import_id=%(imp)s
              and (not %(demo)s or b.run_id is not null)
            union all
            select c.id,c.source_customer_key,c.id::text,null::uuid,null::uuid,p.updated_at,
                   {api_features},null::numeric,null::text,null::boolean,
                   (recent.payload->>'churn_probability')::numeric,recent.payload->>'risk_category',
                   null::text,null::text,null::text,null::int,null::text,recent.id,
                   (recent.payload->>'churn_probability')::numeric*(p.features->>'monthly_charges')::numeric
            from retainiq.api_profiles p join retainiq.customers c on (p.organization_id,p.customer_id)=(c.organization_id,c.id)
            left join lateral (
                select q.id,q.payload from retainiq.api_predictions q where q.organization_id=p.organization_id
                and q.customer_id=p.customer_id and q.snapshot_id is null and q.created_at>=p.updated_at
                and q.model_version=%(version)s order by q.created_at desc,q.id desc limit 1
            ) recent on true
            where p.organization_id=%(org)s and p.archived_at is null and not %(demo)s and %(include_manual)s
          )
          select * from scoped {where} order by {sort} {direction} nulls last,id asc
          limit %(take)s offset %(offset)s
        """).format(
            join_features=join_features,
            api_features=api_features,
            where=sql.SQL("where ")
            + sql.SQL(" and ").join(sql.SQL("({})").format(w) for w in where)
            if where
            else sql.SQL(""),
            sort=sql.Identifier(SORT[filters.sort]),
            direction=sql.SQL("desc" if filters.desc else "asc"),
        )
        if analysis:
            params.update(take=10_001, offset=0)
        if sample_limit is not None:
            params.update(take=sample_limit, offset=0)
        data = records(self.connection.execute(statement, params))
        if analysis and len(data) > 10_000:
            raise ApiError(
                413, "cohort_limit", "Narrow this cohort to 10,000 records or fewer."
            )
        return data, cohort

    def save_customer(self, key, features, actor):
        row = self.connection.execute(
            """
            insert into retainiq.customers(organization_id,source,source_customer_key)
            values(%s,'manual',%s) on conflict(organization_id,source,source_customer_key) do nothing returning id
        """,
            (self.org, key),
        ).fetchone()
        if not row:
            raise ApiError(
                409,
                "customer_exists",
                "This customer identifier is already registered.",
            )
        customer = row["id"]
        self.connection.execute(
            "insert into retainiq.api_profiles(organization_id,customer_id,features) values(%s,%s,%s)",
            (self.org, customer, Jsonb(features)),
        )
        self.audit("api.customer.create", actor, {"customer_id": str(customer)})
        return customer

    def lock_customer(self, customer):
        return checked(
            self.connection.execute(
                """
            select features from retainiq.api_profiles where organization_id=%s and customer_id=%s
            and archived_at is null for update
        """,
                (self.org, customer),
            ).fetchone()
        )

    def update_customer(self, customer, features, actor):
        self.connection.execute(
            """
            update retainiq.api_profiles set features=%s,updated_at=now()
            where organization_id=%s and customer_id=%s and archived_at is null
        """,
            (Jsonb(features), self.org, customer),
        )
        self.audit("api.customer.update", actor, {"customer_id": str(customer)})

    def archive(self, customer, actor):
        self.lock_customer(customer)
        self.connection.execute(
            """
            update retainiq.api_profiles set archived_at=now(),updated_at=now()
            where organization_id=%s and customer_id=%s and archived_at is null
        """,
            (self.org, customer),
        )
        self.audit("api.customer.archive", actor, {"customer_id": str(customer)})

    def save_prediction(self, row, key, payload, actor):
        checksum = fingerprint(
            {
                "customer": row["id"],
                "snapshot": row["snapshot_id"],
                "updated_at": row["updated_at"],
                "model": payload["model_version"],
                "explain": bool(payload.get("explanation")),
            }
        )
        result = self.connection.execute(
            """
            insert into retainiq.api_predictions(organization_id,customer_id,import_id,snapshot_id,model_version,
                idempotency_key,fingerprint,payload)
            values(%s,%s,%s,%s,%s,%s,%s,%s)
            on conflict(organization_id,customer_id,idempotency_key) do nothing returning id
        """,
            (
                self.org,
                row["id"],
                row["import_id"],
                row["snapshot_id"],
                payload["model_version"],
                key,
                checksum,
                Jsonb(payload),
            ),
        ).fetchone()
        if result is None:
            saved = self.connection.execute(
                """
                select id,payload,fingerprint from retainiq.api_predictions
                where organization_id=%s and customer_id=%s and idempotency_key=%s
            """,
                (self.org, row["id"], key),
            ).fetchone()
            if saved["fingerprint"] != checksum:
                raise ApiError(
                    409,
                    "idempotency_conflict",
                    "The key was used for a different input snapshot.",
                )
            return {
                **saved["payload"],
                "prediction_id": saved["id"],
                "import_id": row["import_id"],
            }
        self.audit(
            "api.prediction.save",
            actor,
            {
                "prediction_id": str(result["id"]),
                "model_version": payload["model_version"],
            },
        )
        return {**payload, "prediction_id": result["id"], "import_id": row["import_id"]}

    def predictions(
        self,
        customer=None,
        prediction=None,
        limit=100,
        offset=0,
        *,
        customer_ids=None,
        import_id=None,
    ):
        results = records(
            self.connection.execute(
                """
            select id as prediction_id,customer_id,import_id,created_at,payload
            from retainiq.api_predictions where organization_id=%s and (%s::uuid is null or customer_id=%s)
              and (%s::uuid is null or id=%s)
              and (%s::uuid[] is null or customer_id=any(%s::uuid[]))
              and (%s::uuid is null or import_id=%s)
              order by created_at desc,id desc limit %s offset %s
        """,
                (
                    self.org,
                    customer,
                    customer,
                    prediction,
                    prediction,
                    customer_ids,
                    customer_ids,
                    import_id,
                    import_id,
                    limit,
                    offset,
                ),
            )
        )
        return [
            {
                **row["payload"],
                "prediction_id": row["prediction_id"],
                "customer_id": str(row["customer_id"]),
                "import_id": row["import_id"],
            }
            for row in results
        ]

    def datasets(self, resource=None, limit=100, offset=0):
        return records(
            self.connection.execute(
                """
            select id as dataset_id,dataset,schema_version,source_sha256,processed_sha256,source_rows,
                accepted_rows,rejected_rows,created_at,
                (select details from retainiq.api_import_reports r
                 where (r.organization_id,r.import_id)=(d.organization_id,d.id)) as quality
            from retainiq.dataset_imports d where organization_id=%s and (%s::uuid is null or d.id=%s)
            order by created_at desc,id desc limit %s offset %s
        """,
                (self.org, resource, resource, limit, offset),
            )
        )

    def enqueue(self, actor, kind, key, payload):
        checksum = fingerprint(payload)
        self.connection.execute(
            "select pg_advisory_xact_lock(hashtextextended(%s, 68))",
            (f"{self.org}:{actor}",),
        )
        result = self.connection.execute(
            """
            select id,status,kind,attempts,created_at,updated_at,result,error_code,fingerprint
            from retainiq.api_jobs where organization_id=%s and actor=%s and kind=%s and idempotency_key=%s
        """,
            (self.org, actor, kind, key),
        ).fetchone()
        if result:
            if result["fingerprint"] != checksum:
                raise ApiError(
                    409,
                    "idempotency_conflict",
                    "The key was used for a different operation input.",
                )
        else:
            pending = self.connection.execute(
                """
                select count(*) as total from retainiq.api_jobs
                where organization_id=%s and actor=%s and status in ('queued','running')
            """,
                (self.org, actor),
            ).fetchone()["total"]
            if pending >= 8:
                raise ApiError(
                    429,
                    "queue_limit",
                    "Wait for a pending job to finish before submitting more.",
                    {"Retry-After": "5"},
                )
            result = self.connection.execute(
                """
                insert into retainiq.api_jobs(organization_id,actor,kind,idempotency_key,fingerprint,payload)
                values(%s,%s,%s,%s,%s,%s)
                returning id,status,kind,attempts,created_at,updated_at,result,error_code,fingerprint
            """,
                (self.org, actor, kind, key, checksum, Jsonb(payload)),
            ).fetchone()
            self.audit(
                "api.job.enqueue", actor, {"job_id": str(result["id"]), "kind": kind}
            )
        result.pop("fingerprint")
        return result

    def jobs(self, job=None, limit=100, offset=0):
        return records(
            self.connection.execute(
                """
            select id,status,kind,attempts,created_at,updated_at,result,error_code from retainiq.api_jobs
            where organization_id=%s and (%s::uuid is null or id=%s)
            order by created_at desc,id desc limit %s offset %s
        """,
                (self.org, job, job, limit, offset),
            )
        )

    def cancel(self, job, actor):
        checked(next(iter(self.jobs(job)), None))
        saved = self.connection.execute(
            """
            update retainiq.api_jobs set status='cancelled',payload='{}',lease_until=null,updated_at=now()
            where organization_id=%s and id=%s and status in ('queued','running') returning id
        """,
            (self.org, job),
        ).fetchone()
        if not saved:
            raise ApiError(
                409, "job_terminal", "The job is already in a terminal state."
            )
        self.audit("api.job.cancel", actor, {"job_id": str(job)})
        return self.jobs(job)[0]

    def reports(self, resource=None, limit=100, offset=0):
        return records(
            self.connection.execute(
                """
            select id,kind,format,created_at,expires_at from retainiq.api_reports
            where organization_id=%s and (%s::uuid is null or id=%s)
            order by created_at desc,id desc limit %s offset %s
        """,
                (self.org, resource, resource, limit, offset),
            )
        )

    def download(self, resource, actor):
        row = checked(
            self.connection.execute(
                """
            select id,kind,format,content from retainiq.api_reports where organization_id=%s and id=%s
        """,
                (self.org, resource),
            ).fetchone()
        )
        self.audit("api.report.download", actor, {"report_id": str(resource)})
        return row
