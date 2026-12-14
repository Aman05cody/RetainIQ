# Lecture 07 · SQL Joins, Aggregation and Window Functions

## Prerequisites

Know SELECT, WHERE, primary keys and basic SQL types.

## Learning objectives

- Explain inner, left and lateral joins.
- Predict aggregation grain.
- Build a ranking query with a CTE and a window function.

## Concepts and terminology

An inner join keeps matched pairs. A left join preserves every row on its left even when the match is absent. A lateral subquery can refer to that left row, which helps select its most recent saved prediction. A CTE gives an intermediate query a name. Window functions calculate across a partition without collapsing rows.

Always declare the intended grain before joining. Grouping by account turns many events into one score context. Joining two one-to-many datasets without aggregation can multiply amounts. RetainIQ orders by a timestamp and ID to resolve ties consistently.

## Formula or engineering rule

ROW_NUMBER() OVER (PARTITION BY organization_id, customer_id ORDER BY created_at DESC,id DESC) assigns one rank per prediction within a customer partition. Keep rank 1 for the newest.

## Worked example

Illustrative customer A has two saved predictions and three support rows. Joining them only on customer produces six rows. Choose the latest prediction first and summarize support if needed. Then one customer can remain one row in a dashboard table.

## Read the RetainIQ implementation

Open [backend/retainiq/repositories/store.py](../../../backend/retainiq/repositories/store.py#L219), lines 219–228. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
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
```

1. The lateral query reads a prediction for the current outer customer.
2. Match organization, customer ID, snapshot and model version before choosing.
3. Sort newest first and use id as a deterministic tie breaker.
4. A missing prediction stays visible as an unknown score because the join is left-sided.

The companion guide explains the adjacent workflow and its assumptions. [docs/SQL_ANALYTICS.md](../../../docs/SQL_ANALYTICS.md)

## Workflow

```mermaid
flowchart LR
    N0["Filter tenant"] --> N1
    N1["Define row grain"] --> N2
    N2["Choose latest match"] --> N3
    N3["Aggregate safely"]
```

## Common mistakes

- Counting join rows as customer counts.
- Using raw user-controlled strings as query identifiers.
- Moving a right-side filter to WHERE and accidentally removing unmatched left rows.

## Debugging

Count rows and distinct keys before and after each join. Use EXPLAIN in a disposable database, then inspect whether tenant and timestamp indexes are used.

## Practice

Write a CTE that assigns ROW_NUMBER to saved predictions and returns rank 1 for each scoped customer.

### Solution and how to verify it

In the CTE select organization_id and customer_id with the formula above and filter organization_id using a parameter. In the outer query keep rank 1. Ensure RLS still applies and compare with the current lateral query on duplicate timestamps.

## Interview questions

**When can a left join become effectively an inner join?**

A WHERE predicate that demands a non-null right side discards unmatched left rows.

**How does a window differ from GROUP BY?**

GROUP BY reduces rows to one row per group. A window creates per-row calculations over neighboring rows.

## Quick revision

SQL results follow keys and grain. Match tenant, handle unknowns and use deterministic ordering.
