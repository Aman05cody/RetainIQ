begin;

create schema retainiq;
create schema retainiq_private;
revoke all on schema retainiq, retainiq_private from public;
grant usage on schema retainiq, retainiq_private to authenticated;

-- The operator is a database group. Individual LOGIN roles are provisioned by a trusted admin.
do $$
begin
  if not exists (select 1 from pg_catalog.pg_roles where rolname = 'retainiq_ingest') then
    create role retainiq_ingest nologin nosuperuser nobypassrls;
  end if;
end
$$;
grant usage on schema retainiq, retainiq_private to retainiq_ingest;

create table retainiq.organizations (
  id uuid primary key default gen_random_uuid(),
  name text not null check (length(btrim(name)) > 0),
  kind text not null default 'private' check (kind in ('private', 'demo')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table retainiq.user_profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  display_name text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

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

create table retainiq_private.import_operators (
  login_role name not null,
  organization_id uuid not null,
  user_id uuid not null,
  primary key (login_role, organization_id),
  foreign key (organization_id, user_id)
    references retainiq.organization_memberships(organization_id, user_id)
);
alter table retainiq_private.import_operators enable row level security;

create table retainiq.customers (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references retainiq.organizations(id),
  source text not null check (source <> ''),
  source_customer_key text not null check (source_customer_key <> ''),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, id),
  unique (organization_id, source, source_customer_key)
);

create table retainiq.dataset_imports (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references retainiq.organizations(id),
  dataset text not null,
  source_url text not null,
  source_revision text not null,
  schema_version text not null,
  source_sha256 text not null check (source_sha256 ~ '^[a-f0-9]{64}$'),
  processed_sha256 text not null check (processed_sha256 ~ '^[a-f0-9]{64}$'),
  acquired_at timestamptz not null,
  source_rows integer not null check (source_rows > 0),
  source_columns integer not null check (source_columns > 0),
  accepted_rows integer not null check (accepted_rows > 0),
  rejected_rows integer not null check (rejected_rows >= 0),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (accepted_rows + rejected_rows = source_rows),
  unique (organization_id, id),
  unique (organization_id, dataset, schema_version, source_sha256)
);

create table retainiq.customer_feature_snapshots (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null,
  customer_id uuid not null,
  import_id uuid not null,
  source_row integer not null check (source_row > 0),
  feature_as_of timestamptz,
  gender text,
  senior_citizen smallint check (senior_citizen in (0, 1)),
  partner text,
  dependents text,
  tenure_months integer not null check (tenure_months >= 0),
  phone_service text,
  multiple_lines text,
  internet_service text,
  online_security text,
  online_backup text,
  device_protection text,
  tech_support text,
  streaming_tv text,
  streaming_movies text,
  contract text,
  paperless_billing text,
  payment_method text,
  monthly_charges numeric(14, 2) check (monthly_charges between 0 and 999999999999.99),
  total_charges numeric(14, 2) check (total_charges between 0 and 999999999999.99),
  currency_code text check (currency_code ~ '^[A-Z]{3}$'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, id),
  unique (organization_id, customer_id, id),
  unique (organization_id, customer_id, import_id),
  unique (organization_id, import_id, source_row),
  foreign key (organization_id, customer_id) references retainiq.customers(organization_id, id),
  foreign key (organization_id, import_id) references retainiq.dataset_imports(organization_id, id)
);

create table retainiq.observed_churn_outcomes (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null,
  feature_snapshot_id uuid not null,
  observed_churn boolean not null,
  observed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, feature_snapshot_id),
  foreign key (organization_id, feature_snapshot_id)
    references retainiq.customer_feature_snapshots(organization_id, id)
);
create index snapshots_by_import on retainiq.customer_feature_snapshots (import_id, organization_id);

create table retainiq.model_versions (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references retainiq.organizations(id),
  name text not null,
  version text not null,
  trained_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, id),
  unique (organization_id, name, version)
);

create table retainiq.predictions (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null,
  customer_id uuid not null,
  feature_snapshot_id uuid not null,
  model_version_id uuid not null,
  prediction_as_of timestamptz not null,
  horizon_days integer not null check (horizon_days > 0),
  churn_probability numeric(8, 7) not null check (churn_probability between 0 and 1),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, feature_snapshot_id, model_version_id, prediction_as_of, horizon_days),
  foreign key (organization_id, customer_id, feature_snapshot_id)
    references retainiq.customer_feature_snapshots(organization_id, customer_id, id),
  foreign key (organization_id, model_version_id) references retainiq.model_versions(organization_id, id)
);
create index predictions_by_model on retainiq.predictions (organization_id, model_version_id);

create table retainiq.customer_segments (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references retainiq.organizations(id),
  label text not null,
  version text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, id),
  unique (organization_id, label, version)
);

create table retainiq.customer_segment_assignments (
  organization_id uuid not null,
  customer_id uuid not null,
  segment_id uuid not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (organization_id, customer_id, segment_id),
  foreign key (organization_id, customer_id) references retainiq.customers(organization_id, id),
  foreign key (organization_id, segment_id) references retainiq.customer_segments(organization_id, id)
);
create index segment_assignments_by_segment on retainiq.customer_segment_assignments (organization_id, segment_id);

create table retainiq.retention_campaigns (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references retainiq.organizations(id),
  name text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, id)
);

create table retainiq.retention_interventions (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null,
  campaign_id uuid not null,
  customer_id uuid not null,
  occurred_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  foreign key (organization_id, campaign_id) references retainiq.retention_campaigns(organization_id, id),
  foreign key (organization_id, customer_id) references retainiq.customers(organization_id, id)
);
create index interventions_by_campaign on retainiq.retention_interventions (organization_id, campaign_id);
create index interventions_by_customer on retainiq.retention_interventions (organization_id, customer_id);

create table retainiq.reports (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references retainiq.organizations(id),
  kind text not null,
  parameters jsonb not null default '{}'::jsonb check (jsonb_typeof(parameters) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index reports_by_org on retainiq.reports (organization_id, created_at desc);

create table retainiq.audit_logs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references retainiq.organizations(id),
  actor_role name not null default session_user,
  action text not null,
  details jsonb not null default '{}'::jsonb check (jsonb_typeof(details) = 'object'),
  created_at timestamptz not null default now()
);
create index audit_by_org on retainiq.audit_logs (organization_id, created_at desc);

create function retainiq_private.member_of(target_org uuid, required_roles text[] default null)
returns boolean language sql stable security definer set search_path = ''
as $$
  select exists (
    select from retainiq.organization_memberships membership
    where membership.organization_id = target_org
      and membership.user_id = (select auth.uid())
      and membership.active
      and (required_roles is null or membership.role = any(required_roles))
  );
$$;

create function retainiq_private.demo_operator_of(target_org uuid)
returns boolean language sql stable security definer set search_path = ''
as $$
  select exists (
    select
    from retainiq_private.import_operators operator
    join retainiq.organization_memberships membership using (organization_id, user_id)
    join retainiq.organizations organization on organization.id = operator.organization_id
    where operator.organization_id = target_org
      and operator.login_role = session_user
      and membership.active
      and membership.role in ('owner', 'admin', 'analyst')
      and organization.kind = 'demo'
  );
$$;

create function retainiq_private.touch_updated_at()
returns trigger language plpgsql set search_path = ''
as $$
begin
  new.updated_at := now();
  return new;
end
$$;

revoke all on function retainiq_private.member_of(uuid, text[]),
  retainiq_private.demo_operator_of(uuid), retainiq_private.touch_updated_at() from public;
grant execute on function retainiq_private.member_of(uuid, text[]) to authenticated;
grant execute on function retainiq_private.demo_operator_of(uuid) to retainiq_ingest;

do $$
declare relation text;
begin
  foreach relation in array array[
    'organizations', 'user_profiles', 'organization_memberships', 'customers', 'dataset_imports',
    'customer_feature_snapshots', 'observed_churn_outcomes', 'predictions', 'model_versions',
    'customer_segments', 'customer_segment_assignments', 'retention_campaigns',
    'retention_interventions', 'reports', 'audit_logs'
  ] loop
    execute format('alter table retainiq.%I enable row level security', relation);
    if relation <> 'audit_logs' then
      execute format('create trigger touch_updated_at before update on retainiq.%I
        for each row execute function retainiq_private.touch_updated_at()', relation);
    end if;
  end loop;

  foreach relation in array array[
    'customers', 'dataset_imports', 'customer_feature_snapshots', 'observed_churn_outcomes',
    'model_versions', 'predictions', 'customer_segments', 'customer_segment_assignments', 'retention_campaigns',
    'retention_interventions', 'reports'
  ] loop
    execute format('grant select on retainiq.%I to authenticated', relation);
    execute format('create policy member_read on retainiq.%I for select to authenticated
      using (retainiq_private.member_of(organization_id))', relation);
  end loop;

  foreach relation in array array[
    'customers', 'dataset_imports', 'customer_feature_snapshots', 'observed_churn_outcomes'
  ] loop
    execute format('grant select, insert on retainiq.%I to retainiq_ingest', relation);
    execute format('create policy demo_read on retainiq.%I for select to retainiq_ingest
      using (retainiq_private.demo_operator_of(organization_id))', relation);
    execute format('create policy demo_insert on retainiq.%I for insert to retainiq_ingest
      with check (retainiq_private.demo_operator_of(organization_id))', relation);
  end loop;
end $$;

grant select on retainiq.organizations, retainiq.user_profiles, retainiq.organization_memberships,
  retainiq.audit_logs to authenticated;
create policy organization_member on retainiq.organizations for select to authenticated
  using (retainiq_private.member_of(id));
create policy own_profile on retainiq.user_profiles for select to authenticated
  using (user_id = (select auth.uid()));
create policy members_self_or_admin on retainiq.organization_memberships for select to authenticated
  using ((active and user_id = (select auth.uid()))
    or retainiq_private.member_of(organization_id, array['owner', 'admin']));
create policy audit_admin on retainiq.audit_logs for select to authenticated
  using (retainiq_private.member_of(organization_id, array['owner', 'admin']));
grant select on retainiq.organizations to retainiq_ingest;
create policy operator_organization on retainiq.organizations for select to retainiq_ingest
  using (retainiq_private.demo_operator_of(id));
grant insert (organization_id, action, details) on retainiq.audit_logs to retainiq_ingest;
create policy operator_audit on retainiq.audit_logs for insert to retainiq_ingest
  with check (retainiq_private.demo_operator_of(organization_id) and action = 'dataset_imported');

commit;
