# Durable background jobs

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> running
    queued --> cancelled
    running --> completed
    running --> queued: bounded transient retry
    running --> running: expired lease reclaimed
    running --> failed
```

The API returns 202 with a pollable ID. An advisory transaction lock serializes requests by workspace and actor. Each caller can have up to eight pending jobs. The operation kind and caller-scoped idempotency key identify a job. Replaying the request returns the original job, and changing the payload under the same key returns 409.

The worker's separate pool leases one row with `FOR UPDATE SKIP LOCKED`, increments the attempt and sets a two-minute expiry. A second transaction assumes the original actor, verifies membership and locks that exact attempt. Domain changes and the completed status commit together. A crash before commit rolls back the domain transaction. An expired lease may be reclaimed, up to three attempts. The test suite verifies reclaiming an expired lease in PostgreSQL.

Poll `GET /api/v1/jobs/{id}` to track status and attempt, safe error codes and terminal results. Progress is stage-based. Cancellation clears pending payloads. A running transaction can finish before cancellation takes the row lock. Upload bytes are cleared on terminal states. Report blobs expire after 24 hours and the worker removes them in bounded sweeps. Terminal job metadata supports audit and replay.

Each enabled process consumes one job at a time and polls about every 600 ms while idle. Jobs use bounded input sizes and database statement/lock timeouts. Native CPU calls are not forcibly interrupted. Job retention and worker supervision remain deployment responsibilities.
