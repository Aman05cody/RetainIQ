# Lecture 25 · Repositories, SQLAlchemy Concepts and Background Jobs

## Prerequisites

Know transactions, SQL parameters and HTTP request boundaries.

## Learning objectives

- Explain repositories and the alternative ORM pattern.
- Distinguish asynchronous requests from durable jobs.
- Explain leases, retries and idempotency.

## Concepts and terminology

A repository translates domain operations into database queries and keeps policy-aware parameterization close to the persistence layer. SQLAlchemy can provide a query expression language and an ORM session abstraction. RetainIQ actually uses Psycopg SQL repositories rather than SQLAlchemy; this makes explicit PostgreSQL policies, RLS context and SQL convenient to study.

Async request handling lets a server wait for network events efficiently. It does not make CPU-heavy inference magically fast. A durable background job stores work in PostgreSQL, uses a lease to select a worker and commits the result atomically with the job update.

## Formula or engineering rule

Idempotent operation identity = tenant + actor + kind + request key, captured with a payload fingerprint. Lease attempt counters prevent a stale worker from publishing over a newer attempt.

## Worked example

Illustrative import gets request key k1 and six rows. The HTTP request times out after enqueueing. Resubmitting k1 with the same data does not create a second job. Resubmitting the same key with different bytes conflicts.

## Read the RetainIQ implementation

Open [backend/retainiq/jobs/worker.py](../../../backend/retainiq/jobs/worker.py#L98), lines 98–109. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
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
```

1. Update only the expected organization and running lease attempt.
2. Store the completed result and clear transient payload/lease fields.
3. Verify one row changed before considering the job committed.
4. Record a scoped audit event as part of the same operation.

The companion guide explains the adjacent workflow and its assumptions. [docs/BACKGROUND_JOBS.md](../../../docs/BACKGROUND_JOBS.md)

## Workflow

```mermaid
flowchart LR
    N0["Validated request"] --> N1
    N1["Queue with idempotency key"] --> N2
    N2["Claim lease"] --> N3
    N3["Work"] --> N4
    N4["Atomic publish"]
```

## Common mistakes

- Keeping pending work only in a request coroutine.
- Retrying non-idempotent writes with new identifiers.
- Logging entire upload payloads.

## Debugging

Inspect the job state, attempt count, error code and membership. With an isolated fixture verify a repeated key and simulate a stale lease.

## Practice

Design a test for a completed report requested twice with the same key but two distinct filter bodies.

### Solution and how to verify it

Queue the first report, then submit the second body with the same key. The API should refuse the mismatched fingerprint. Read the one authorized job and verify its file corresponds to the initial filter.

## Interview questions

**What does an ORM session provide?**

It tracks mapped entities and transaction-related persistence operations at a higher API level. RetainIQ chooses explicit SQL for its RLS-heavy queries.

**Why should job claims be durable?**

A server restart or timeout should not erase legitimate queued work or permit uncontrolled duplicate execution.

## Quick revision

Parameterization protects query values; durable queues and transactional checks protect asynchronous state.
