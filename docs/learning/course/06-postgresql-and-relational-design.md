# Lecture 06 · PostgreSQL and Relational Design

## Prerequisites

Know what a table, row and column represent.

## Learning objectives

- Recognize a primary key, foreign key and composite uniqueness constraint.
- Explain normalization and snapshots.
- Relate organization membership to authorization.

## Concepts and terminology

Normalization places each kind of fact with the entity it describes. Organization memberships associate a user with an organization and represent a relationship with attributes. A customer snapshot keeps observed features from one import rather than saving values in an unstructured spreadsheet.

A composite key contains more than one column. Including organization_id in a reference prevents valid IDs from different tenants from being combined. Database policies separately decide whether an actor can read or write the matching row.

## Formula or engineering rule

Membership has one row per (organization_id, user_id). A one-to-many relationship has a unique parent key and potentially repeated child foreign keys.

## Worked example

Illustrative customer identifiers X appear in a report for organization A and customer record in B. Joining only on X may combine records if the domain key is organization-local. Matching both organization and identifier removes that ambiguity before any visibility policy is applied.

## Read the RetainIQ implementation

Open [supabase/migrations/20261212000100_data_foundation.sql](../../../supabase/migrations/20261212000100_data_foundation.sql#L33), lines 33–44. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```sql
create table retainiq.organization_memberships (
  organization_id uuid not null references retainiq.organizations(id),
  user_id uuid not null references retainiq.user_profiles(user_id),
  role text not null check (role in ('owner', 'admin', 'analyst', 'viewer')),
  active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (organization_id, user_id)
);
create index memberships_by_user on retainiq.organization_memberships (user_id, organization_id)
  where active;

```

1. The organization and user IDs both refer to existing parent records.
2. Role validation limits supported values at the database boundary.
3. Activity is represented separately from role.
4. The composite primary key rules out duplicate memberships for one actor in one organization.
5. The active-membership index supports identity discovery efficiently.

The companion guide explains the adjacent workflow and its assumptions. [docs/DATABASE_SCHEMA.md](../../../docs/DATABASE_SCHEMA.md)

## Workflow

```mermaid
flowchart LR
    N0["Identity"] --> N1
    N1["Organization membership"] --> N2
    N2["Composite foreign key"] --> N3
    N3["Tenant-scoped snapshot"]
```

## Common mistakes

- Treating application filtering as the sole security boundary.
- Adding duplicated summary counts without defining their refresh behavior.

## Debugging

Inspect constraints before changing a foreign key. Verify that the migration applies to a new scratch database, and test the same lookup as an owner and outsider.

## Practice

Draw an organization, user profile and membership relationship. Add a uniqueness rule that stops duplicate invites from creating duplicate memberships.

### Solution and how to verify it

Connect each parent to memberships one-to-many and label the membership pair as its primary key. The invite service adds a single-use token check and the database still enforces the pair key at insert time.

## Interview questions

**Why normalize memberships separately?**

A user can participate in many organizations and can have a different role in each.

**Why include tenant ID in a compound foreign key?**

It prevents references that mix tenant data even if the referenced ID exists elsewhere.

## Quick revision

Schema constraints enforce identity and integrity. RLS enforces visibility.
