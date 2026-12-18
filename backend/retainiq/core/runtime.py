"""Application-scoped connection pool, pinned models and bounded instrumentation."""

import json
import logging
from collections import Counter, OrderedDict
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore, Lock
from time import perf_counter

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool


class Counters:
    def __init__(self):
        self.values = Counter()
        self.lock = Lock()

    def event(self, name, elapsed=0):
        with self.lock:
            self.values[f"{name}_count"] += 1
            self.values[f"{name}_seconds_total"] += elapsed

    def snapshot(self):
        with self.lock:
            return dict(self.values)


def make_pool(secret, size):
    pool = ConnectionPool(
        secret.get_secret_value(),
        min_size=0,
        max_size=size,
        timeout=3,
        max_waiting=12,
        kwargs={"row_factory": dict_row, "connect_timeout": 3},
        open=False,
    )
    pool.open()
    try:
        with pool.connection() as connection:
            role = connection.execute("""select rolsuper,rolbypassrls,rolinherit
                from pg_catalog.pg_roles where rolname=current_user""").fetchone()
            if role["rolsuper"] or role["rolbypassrls"] or role["rolinherit"]:
                raise ValueError(
                    "Unsafe database role. Provision a NOINHERIT, non-BYPASSRLS application login."
                )
            connection.execute("set local role authenticated")
    except Exception:
        pool.close()
        raise
    return pool


class Runtime:
    def __init__(self, settings):
        self.settings = settings
        self.archive_directory = None
        self.pool = self.worker_pool = self.models = self.segments = None
        self.stats = Counters()
        self.tenant_inference = OrderedDict()
        self.inference_lock = Lock()
        self.compute = BoundedSemaphore(settings.inference_slots)
        self.artifact_root = (
            settings.artifact_root or Path(__file__).resolve().parents[3] / "artifacts"
        )

    def measure_prediction(self, org, label, fn, *args):
        start = perf_counter()
        result = self.work(label, fn, *args)
        rows = result if isinstance(result, list) else [result]
        with self.inference_lock:
            values = self.tenant_inference.setdefault(org, Counter())
            self.tenant_inference.move_to_end(org)
            if len(self.tenant_inference) > 256:
                self.tenant_inference.popitem(last=False)
            values["requests"] += 1
            values["attempted_rows"] += len(rows)
            values["validation_failures"] += sum("error" in row for row in rows)
            duration = perf_counter() - start
            values["total_seconds"] += duration
            values[f"{label}_count"] += 1
            values[f"{label}_seconds_total"] += duration
        return result

    def prediction_activity(self, org):
        with self.inference_lock:
            counts = self.tenant_inference.get(org, {})
            requests = counts.get("requests", 0)
            return {
                "requests": requests,
                "attempted_rows": counts.get("attempted_rows", 0),
                "validation_failures": counts.get("validation_failures", 0),
                "inference_count": counts.get("inference_count", 0),
                "inference_seconds_total": counts.get("inference_seconds_total", 0),
                "batch_inference_count": counts.get("batch_inference_count", 0),
                "batch_inference_seconds_total": counts.get("batch_inference_seconds_total", 0),
                "average_request_ms": 1000 * counts.get("total_seconds", 0) / requests if requests else None,
            }

    def open(self):
        for label, secret in (
            ("pool", self.settings.api_database_url),
            ("worker_pool", self.settings.worker_database_url),
        ):
            if secret:
                try:
                    setattr(
                        self,
                        label,
                        make_pool(
                            secret, self.settings.pool_size if label == "pool" else 2
                        ),
                    )
                except Exception:
                    self.stats.event("database_startup_failure")
        if self.settings.artifact_archive_sha256:
            from retainiq.core.frozen_artifacts import restore

            self.artifact_root.mkdir(parents=True, exist_ok=True)
            self.archive_directory = TemporaryDirectory(dir=self.artifact_root)
            self.artifact_root = restore(
                self.pool, Path(self.archive_directory.name), self.settings.artifact_archive_sha256,
                self.settings.model_version, self.settings.segmentation_version,
            )
        if (self.pool and self.settings.demo_org_id and self.settings.demo_actor_id
                and not self.settings.demo_run_id):
            from retainiq.repositories.store import set_subject
            from psycopg import Error
            from psycopg_pool import PoolTimeout

            logger = logging.getLogger("retainiq")
            try:
                with self.pool.connection() as connection:
                    connection.execute("set transaction read only")
                    set_subject(connection, self.settings.demo_actor_id)
                    row = connection.execute("""
                        select count(*) as snapshots
                        from retainiq.customer_feature_snapshots s
                        join retainiq.organizations o on o.id=s.organization_id
                        where o.kind='demo' and o.id=%s
                    """, (self.settings.demo_org_id,)).fetchone()
                logger.info("demo_snapshot_read", extra={"fields": row})
            except (Error, PoolTimeout):
                logger.warning("demo_snapshot_read_unavailable")
        if self.settings.model_version:
            try:
                from ml.registry import load_bundle
                from ml.inference import InferenceService

                directory = self.artifact_root / "retainiq-ml"
                pinned = load_bundle(directory, self.settings.model_version)
                folder = directory / self.settings.model_version
                self.model_report = json.loads(
                    (folder / "report.json").read_text(encoding="utf-8")
                )
                self.feature_report = json.loads(
                    (folder / "features.json").read_text(encoding="utf-8")
                )
                self.models = InferenceService(pinned)
            except Exception:
                self.stats.event("model_load_failure")
        if self.settings.segmentation_version:
            try:
                from ml.registry import load_bundle

                self.segments = load_bundle(
                    self.artifact_root / "retainiq-segmentation",
                    self.settings.segmentation_version,
                )
            except Exception:
                self.stats.event("segmentation_load_failure")

    def close(self):
        if self.archive_directory:
            self.archive_directory.cleanup()
        for pool in (self.pool, self.worker_pool):
            if pool:
                pool.close()

    def readiness(self):
        checks = {
            "database": "unavailable",
            "model": "ready" if self.models else "unavailable",
            "segmentation": "ready" if self.segments else "unavailable",
            "worker": "ready"
            if getattr(self, "worker_alive", False)
            else ("unavailable" if self.settings.worker_database_url else "disabled"),
            "demo": "disabled" if not self.settings.demo_org_id else "unavailable",
        }
        if self.pool:
            try:
                with self.pool.connection() as connection:
                    connection.execute("set local role authenticated")
                    connection.execute("select id from retainiq.api_jobs limit 0")
                    checks["database"] = "ready"
                    if (
                        self.settings.demo_org_id
                        and self.settings.demo_actor_id
                        and self.settings.demo_run_id
                    ):
                        from retainiq.repositories.store import set_subject

                        set_subject(connection, self.settings.demo_actor_id)
                        demo = connection.execute(
                            """
                            select 1 from retainiq.bi_runs r
                            join retainiq.organizations o on o.id=r.organization_id and o.kind='demo'
                            join retainiq.organization_memberships m
                              on m.organization_id=o.id and m.user_id=%s and m.role='viewer' and m.active
                            join retainiq.model_versions v on v.id=r.model_version_id and v.organization_id=o.id
                            where r.organization_id=%s and r.id=%s and v.version=%s and r.segmentation_version=%s
                        """,
                            (
                                self.settings.demo_actor_id,
                                self.settings.demo_org_id,
                                self.settings.demo_run_id,
                                self.settings.model_version,
                                self.settings.segmentation_version,
                            ),
                        ).fetchone()
                        checks["demo"] = "ready" if demo else "unavailable"
            except Exception:
                self.stats.event("database_readiness_failure")
        return checks

    def work(self, label, call, *args, **kwargs):
        from retainiq.api.errors import ApiError

        if not self.compute.acquire(blocking=False):
            raise ApiError(
                429,
                "compute_busy",
                "The compute limit is reached. Retry shortly.",
                {"Retry-After": "1"},
            )
        start = perf_counter()
        try:
            return call(*args, **kwargs)
        finally:
            self.stats.event(label, perf_counter() - start)
            self.compute.release()
