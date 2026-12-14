# PostgreSQL integration

Run migrations in order. An existing Phase 5 database needs `20261213000300_api_platform.sql` and `20261213000400_api_read_performance.sql`. Use an administrator for migrations and distinct `NOINHERIT NOSUPERUSER NOBYPASSRLS` runtime logins. Run `supabase/local/bootstrap.sql` only when initializing standalone PostgreSQL. Hosted Supabase already supplies Auth identities.

`runtime.make_pool` rejects elevated role attributes and bounds connections. `set_subject` changes role and claims inside the current transaction and sets UTC, statement and lock timeouts. `auth.uid()` then supplies the requester to the RLS policy. `Store.cohort` picks the requested or newest private import, or the pinned public run. `Store.customers` joins on tenant and resource, then uses a lateral subquery for the newest saved score matching the model and snapshot. Manual profiles use their edit timestamp to rule out stale predictions.

Filter values are bound. Sort identifiers come from an allowlist. `NULLS LAST, id ASC` defines deterministic tie-breaking and `limit+1` detects a next page. The read performance migration changes repeated membership calls into an equivalent active-membership set that PostgreSQL can reuse in a statement. Compare both with `EXPLAIN (ANALYZE, BUFFERS)` in a local scoped query.

The import worker computes source and processed SHA-256 hashes, inserts metadata, uses COPY into a transaction-local staging table, and joins staged rows to scoped customers. Outcomes, snapshots and the quality report commit together. Rejected rows are omitted and reason codes with row numbers are previewed. Zero acceptable rows fail. Source checksums deduplicate per organization and schema. The exact ordered IBM-compatible contract is required in Phase 6.

Customer deletion archives manual profiles with audit. Authorized historical predictions retain lineage. Imported snapshots remain immutable. See [local startup](learning/PHASE_06_BACKEND_ENGINEERING.md).
