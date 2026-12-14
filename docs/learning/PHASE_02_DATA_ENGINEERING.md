# Phase 2 learning guide

## Follow a data record

Data engineering makes data reliable and useful across systems. In RetainIQ, `acquire` verifies the byte identity of a published file, `prepare` converts its records to a checked analytical contract, `load` inserts one scoped version into PostgreSQL, and `export` turns a repeatable-read snapshot into files for BI.

Structured data has known fields and types, like the IBM CSV and PostgreSQL relations. Unstructured inputs, such as support transcripts, need parsing, access controls and provenance of their own. This pipeline expects structured CSV. Provenance is the chain of source, publisher revision, acquisition time, dimensions, and checksum that lets someone verify where a result came from.

**ETL** extracts, transforms, and then loads data. The Python cleaning pass happens before COPY here. **ELT** loads raw inputs and transforms them within the database. The PostgreSQL staging joins are convenient database-side transformations within this ETL pipeline. Trace the boundary in [pipeline.py](../../backend/retainiq/data/pipeline.py) and [database.py](../../backend/retainiq/data/database.py).

## Read the validation code

1. `read_rows` matches the exact source header and numbers records from one. The ordinal remains stable when an earlier row is rejected. Width checks prevent a shifted value from landing in the wrong field.
2. `clean` trims every field, maps recognized category values back to canonical spelling, and applies the type rules from the schema. `str.fullmatch` checks the entire numeric string before conversion. A bad value receives a field-specific reason.
3. Structural categories such as `No internet service` mean a customer could not adopt that add-on. They carry information distinct from a missing value. Eleven actual total-charge cells contained whitespace at zero tenure, so the pipeline leaves them null. Zero is a numeric amount and would convey different information.
4. Normalized identical rows are counted as duplicates. Conflicting records for the same customer ID are quarantined together. Deleting or clipping unusually high valid charges would bias the financial distribution.
5. The NumPy summary measures quartiles and means. JSON supports automated checks, and Markdown supports review. A separate reject file stores ordinal and reason without repeating an invalid personal field.

Data leakage occurs when a model learns information unavailable at scoring time. RetainIQ's future target is a forward churn outcome at a defined horizon. The benchmark's undated label cannot establish that its charges and services were available before churn. A learned imputer or scaler would also leak validation information if fit on all records. This phase performs fixed, documented cleaning rules and keeps the label out of the database feature snapshot.

## Relational database and security

A PostgreSQL table holds rows with types and constraints. A **primary key** uniquely identifies a row. A **foreign key** guarantees a referenced parent exists. Normalization gives separate homes to repeated facts and concepts. Customer identity lives in `customers`, import lineage in `dataset_imports`, changeable fields in `customer_feature_snapshots`, and the target in `observed_churn_outcomes`. The same customer can appear in a later import without duplicating its identity.

Read the [database schema and ER diagram](../DATABASE_SCHEMA.md). An organization ID is part of the feature snapshot's foreign key to the customer. A customer from a different tenant therefore fails when written through a valid but mismatched tenant ID. An index is an auxiliary structure that can accelerate searches and joins. Every index has a storage and write cost. Inspect the active membership partial index, the unique import key, and the import lookup index before adding a new index.

A transaction groups writes so they all commit or all roll back. Read the ordered statements in `load`. Reserving the unique import serializes competing submissions. A failure during COPY or any later insert rolls back that reservation. Concurrent and rollback tests verify both behaviors.

A multi-tenant system shares infrastructure while giving each organization isolation. PostgreSQL **row-level security** checks visibility and allowed writes on rows, in addition to normal grants. The membership policy looks up the authenticated subject at query time. The import policy checks the login role against a demo-organization binding and an active membership. Security-invoker views preserve these policies when analysts query an aggregate shape.

## Read the SQL

- The [portfolio query](../../analytics/sql/01_portfolio.sql) filters before aggregating. `count(*)` counts all snapshot rows. `count(observed_churn)` counts only labels. Casting a boolean to 0 or 1 makes its average the share of observed Yes labels.
- The [analytical view](../../supabase/migrations/20261212000200_analytics_views.sql) uses an INNER JOIN to combine required subscription and financial views at their common grain. Its LEFT JOIN adds labels while preserving snapshots without one.
- The [segments query](../../analytics/sql/02_segments.sql) uses a CASE expression to bucket tenure. The CTE gives that temporary result a name. GROUP BY summarizes each group and HAVING filters groups after aggregation.
- The [service and value query](../../analytics/sql/03_service_and_value.sql) uses window functions to calculate across customers without losing their individual rows. `DENSE_RANK` assigns the same rank to equal charges and leaves no rank gaps. A grouped subquery computes each currency group's mean once, then a join associates that mean with each customer.

## From SQL to BI

Business intelligence gives analysts reproducible metrics and filters. A **dimension** describes business entities and a **fact** describes an observation or measurement at a declared grain. A star schema places facts around shared dimensions. The exported shape is a small star with a customer-to-snapshot dimension chain. The snapshot ties to financial, outcome and future prediction facts. A Date dimension becomes appropriate when observations have source dates.

## Exercises

1. Reacquire and prepare the dataset twice. Compare the raw and processed hashes. Explain why import system timestamps are distinct from business event time.
2. Change a local synthetic test fixture to set `PhoneService=No` and `MultipleLines=Yes`. Run the validation tests and inspect the reason code.
3. Compare `count(*)` and `count(observed_churn)` in the portfolio query. Explain their difference if a later import includes unlabeled snapshots.
4. Run the SQL analytics as the local demo operator. Explain why an unrelated organization cannot be seen even if its UUID is known.
5. Use EXPLAIN on an import-scoped SELECT and compare available indexes to the plan. Small tables may still favor a sequential scan.

## Interview questions

- When would ELT be a better fit than a file-first ETL pipeline?
- What problem does a composite foreign key solve that RLS alone does not?
- How do a unique constraint and a transaction make an import retry safe?
- What is the difference between a LEFT JOIN and an INNER JOIN when outcomes are incomplete?
- How do `DENSE_RANK` and `ROW_NUMBER` treat ties?
- Why can the benchmark support churn proportions without supporting a monthly churn rate?
- Which newly sourced fields would let you validate a 30-day churn model against time?

Use the [Windows ETL walkthrough](../ETL_PIPELINE.md) and [measured data report](../DATA_QUALITY_REPORT.md) to work through these examples.
