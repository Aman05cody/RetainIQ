"""PostgreSQL-backed lease worker with transactionally fenced completion."""

import base64
import logging
from threading import Event, Thread
from time import perf_counter

from psycopg import OperationalError
from psycopg.errors import QueryCanceled, SerializationFailure
from psycopg.types.json import Jsonb
from psycopg_pool import PoolTimeout

from retainiq.api.errors import ApiError
from retainiq.dependencies.auth import Scope
from retainiq.repositories.store import Store, set_subject
from retainiq.schemas.platform import Batch, FileReport
from retainiq.services import exports, ingestion, platform

logger = logging.getLogger("retainiq.worker")


class Worker:
    def __init__(self, runtime):
        self.runtime = runtime
        self.stop = Event()
        self.thread = Thread(target=self.loop, name="retainiq-worker", daemon=True)

    def start(self):
        self.thread.start()

    def close(self):
        self.stop.set()
        self.thread.join(timeout=8)

    def claim(self):
        with self.runtime.worker_pool.connection() as connection:
            connection.execute("set local statement_timeout='5s'")
            connection.execute("set local role retainiq_job_worker")
            connection.execute("select retainiq_private.api_cleanup_reports()")
            return connection.execute(
                "select * from retainiq_private.api_claim_job()"
            ).fetchone()

    def abandon(self, job, retry, reason):
        with self.runtime.worker_pool.connection() as connection:
            connection.execute("set local role retainiq_job_worker")
            connection.execute(
                "select retainiq_private.api_abandon_job(%s,%s,%s,%s)",
                (job["id"], job["attempts"], retry, reason),
            )

    def process(self, job):
        with self.runtime.worker_pool.connection() as connection:
            set_subject(connection, job["actor"])
            store = Store(connection, job["organization_id"], self.runtime.settings)
            membership = store.membership(job["actor"])
            if not membership:
                raise ApiError(
                    403, "membership_revoked", "Job owner authorization was revoked."
                )
            scope = Scope(
                job["actor"],
                job["organization_id"],
                membership["role"],
                False,
                membership["kind"],
                store,
                self.runtime,
            )
            scope.writable()
            active = connection.execute(
                """
                select id from retainiq.api_jobs where organization_id=%s and id=%s and status='running'
                  and attempts=%s for update
            """,
                (scope.org, job["id"], job["attempts"]),
            ).fetchone()
            if active is None:
                return
            kind, payload = job["kind"], job["payload"]
            if kind == "import":
                result = ingestion.ingest(
                    store, base64.b64decode(payload["csv"], validate=True)
                )
            elif kind == "predictions":
                request = Batch.model_validate(payload)
                rows = platform.batch(scope, request, job_key=str(job["id"]))
                result = {
                    "items": platform.safe(rows),
                    "count": len(rows),
                    "errors": sum("error" in row for row in rows),
                }
            elif kind == "report":
                result = exports.generate(scope, FileReport.model_validate(payload))
            else:
                raise ApiError(422, "unknown_job", "The job kind is unsupported.")
            # Updates and domain writes commit under the same row lock and revoked memberships fail RLS.
            changed = connection.execute(
                """
                update retainiq.api_jobs set status='completed',result=%s,payload='{}',updated_at=now(),
                   lease_until=null,error_code=null where organization_id=%s and id=%s and attempts=%s
            """,
                (Jsonb(result), scope.org, job["id"], job["attempts"]),
            ).rowcount
            if changed != 1:
                raise ApiError(
                    409, "job_state_changed", "The job lease or permission changed."
                )
            store.audit(
                "api.job.complete",
                scope.actor,
                {"job_id": str(job["id"]), "kind": kind},
            )
        logger.info(
            "job_completed",
            extra={
                "fields": {
                    "job_id": str(job["id"]),
                    "organization_ref": str(job["organization_id"]),
                    "kind": job["kind"],
                    "model_version": self.runtime.settings.model_version,
                }
            },
        )

    def loop(self):
        while not self.stop.is_set():
            job = None
            try:
                job = self.claim()
                self.runtime.worker_alive = True
                if job:
                    started = perf_counter()
                    self.process(job)
                    self.runtime.stats.event("job_completed", perf_counter() - started)
            except Exception as error:
                self.runtime.stats.event("job_failure")
                if job is None:
                    self.runtime.worker_alive = False
                logger.warning(
                    "job_failure",
                    extra={
                        "fields": {
                            "job_id": str(job["id"]) if job else None,
                            "error_type": type(error).__name__,
                            "code": getattr(error, "code", "worker_error"),
                        }
                    },
                )
                if job:
                    retry = isinstance(
                        error,
                        (
                            OperationalError,
                            PoolTimeout,
                            SerializationFailure,
                            QueryCanceled,
                        ),
                    ) or (isinstance(error, ApiError) and error.status in {429, 503})
                    try:
                        self.abandon(
                            job, retry, getattr(error, "code", "processing_failed")
                        )
                    except Exception:
                        self.runtime.stats.event("job_abandon_failure")
            if job is None:
                self.stop.wait(0.6)
