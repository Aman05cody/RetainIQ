# Database schema and tenant boundaries

The [database migration](../supabase/migrations/20261212000100_data_foundation.sql) uses PostgreSQL 16 locally and Supabase-style `auth.users` and `auth.uid()` in a managed database. The second [migration](../supabase/migrations/20261212000200_analytics_views.sql) creates security-invoker reporting views. A [local bootstrap](../supabase/local/bootstrap.sql) supplies these authentication interfaces for plain PostgreSQL tests. It belongs in local development and test databases.

```mermaid
erDiagram
    AUTH_USER ||--o| USER_PROFILE : has
    USER_PROFILE ||--o{ ORGANIZATION_MEMBERSHIP : holds
    ORGANIZATION ||--o{ ORGANIZATION_MEMBERSHIP : grants
    ORGANIZATION_MEMBERSHIP ||--o{ IMPORT_OPERATOR : authorizes
    ORGANIZATION ||--o{ CUSTOMER : owns
    ORGANIZATION ||--o{ DATASET_IMPORT : scopes
    CUSTOMER ||--o{ CUSTOMER_FEATURE_SNAPSHOT : has
    DATASET_IMPORT ||--o{ CUSTOMER_FEATURE_SNAPSHOT : contains
    CUSTOMER_FEATURE_SNAPSHOT ||--o| OBSERVED_CHURN_OUTCOME : has
    CUSTOMER_FEATURE_SNAPSHOT ||--o{ PREDICTION : supports
    ORGANIZATION ||--o{ MODEL_VERSION : owns
    MODEL_VERSION ||--o{ PREDICTION : generates
    ORGANIZATION ||--o{ CUSTOMER_SEGMENT : defines
    CUSTOMER_SEGMENT ||--o{ CUSTOMER_SEGMENT_ASSIGNMENT : groups
    CUSTOMER ||--o{ CUSTOMER_SEGMENT_ASSIGNMENT : belongs
    ORGANIZATION ||--o{ RETENTION_CAMPAIGN : owns
    RETENTION_CAMPAIGN ||--o{ RETENTION_INTERVENTION : records
    CUSTOMER ||--o{ RETENTION_INTERVENTION : receives
    ORGANIZATION ||--o{ REPORT : owns
    ORGANIZATION ||--o{ AUDIT_LOG : records
```

| Relation | Grain and integrity |
| --- | --- |
| Organizations, profiles, memberships | One organization with a private/demo classification. Profile references a Supabase user. Membership key is organization and user, with an active flag and checked role. |
| Import operators | One explicit database login and organization binding, tied to an existing membership. Private schema and server-side provisioning. |
| Customers and imports | A source key is unique within its source and organization. An import is unique by organization, dataset, schema version and raw SHA-256. |
| Feature snapshots | One row per customer and import, with an independent source ordinal. Nullable `feature_as_of` is reserved for dates supplied by the source. Exact-decimal charges retain their unit and unknown currency. |
| Observed outcomes | At most one publisher outcome per snapshot. Labels carry their own dated observation when available. |
| Model versions and predictions | Separate model registry and forward prediction facts. A prediction requires a timestamp, positive horizon, probability in [0, 1], and a tenant-scoped snapshot, customer, and model. |
| Segments and assignments | Versioned segment name with a join table linking tenant-matched customers. |
| Campaigns and interventions | An intervention links a tenant-matched campaign and customer. |
| Reports and audit records | Tenant-scoped report definition, plus an append-only audit log with login role and structured details. |

Compound references such as `(organization_id, customer_id)` prevent a valid UUID in one organization from satisfying a foreign key in another. Uniqueness also provides indexes for main joins and idempotency checks. Additional indexes cover import filtering, active memberships, audit scans and campaign/segment lookups. Mutable entities have creation and update timestamps. Source observation and prediction time are domain fields distinct from system time.

## Access paths

- Authenticated users have read grants under RLS. Policies recheck current active membership with the verified Supabase subject. The local tests simulate the subject at the PostgreSQL boundary. Inactive members lose access and owner/admin roles are required to read audit records. Profiles are self-readable.
- The dedicated database group `retainiq_ingest` has limited insert and select grants with separate RLS policies. A login must map via `session_user` to an active owner, admin or analyst of the explicit **demo** organization. The importer never needs service or migration credentials. A privileged administrator provisions roles and memberships.
- RLS helpers live in `retainiq_private`, use schema-qualified SQL and an empty search path, and have restricted execute grants. Security-invoker analytics views enforce the caller's table policies. Anonymous roles receive no schema access. The demo remains separately scoped by membership.
- Keep `retainiq` and `retainiq_private` out of Supabase exposed schemas for this phase. The FastAPI surface remains process health and version. A hosted deployment, Auth login flow and production private-data ingestion are later steps.

Database owners can bypass RLS for maintenance. Only narrowly scoped service roles belong in runtime configuration. Local development setup and actual database checks are described in the [ETL guide](ETL_PIPELINE.md).
