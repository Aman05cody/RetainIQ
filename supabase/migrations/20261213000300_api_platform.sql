begin;

create function retainiq_private.api_write_allowed(target uuid, roles text[])
returns boolean language sql stable security definer set search_path=''
as $$
  select retainiq_private.member_of(target, roles) and exists(
    select 1 from retainiq.organizations where id=target and kind='private'
  )
$$;
revoke all on function retainiq_private.api_write_allowed(uuid,text[]) from public;
grant execute on function retainiq_private.api_write_allowed(uuid,text[]) to authenticated;

create table retainiq.api_profiles (
  organization_id uuid not null,
  customer_id uuid not null,
  features jsonb not null check(jsonb_typeof(features)='object'),
  archived_at timestamptz,
  updated_at timestamptz not null default now(),
  primary key(organization_id,customer_id),
  foreign key(organization_id,customer_id) references retainiq.customers(organization_id,id)
);
create table retainiq.api_import_reports (
  organization_id uuid not null,
  import_id uuid not null,
  details jsonb not null,
  primary key(organization_id,import_id),
  foreign key(organization_id,import_id) references retainiq.dataset_imports(organization_id,id)
);
create table retainiq.api_predictions (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null,
  customer_id uuid not null,
  import_id uuid,
  snapshot_id uuid,
  model_version text not null check(model_version ~ '^[0-9a-f]{16}$'),
  idempotency_key text not null,
  fingerprint text not null,
  payload jsonb not null check(jsonb_typeof(payload)='object'),
  created_at timestamptz not null default now(),
  unique(organization_id,customer_id,idempotency_key),
  check ((import_id is null) = (snapshot_id is null)),
  foreign key(organization_id,customer_id) references retainiq.customers(organization_id,id),
  foreign key(organization_id,customer_id,snapshot_id)
    references retainiq.customer_feature_snapshots(organization_id,customer_id,id),
  foreign key(organization_id,import_id,snapshot_id)
    references retainiq.customer_feature_snapshots(organization_id,import_id,id)
);
create index api_predictions_latest on retainiq.api_predictions(organization_id,customer_id,model_version,created_at desc,id desc);

create table retainiq.api_jobs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references retainiq.organizations(id),
  actor uuid not null references retainiq.user_profiles(user_id),
  kind text not null check(kind in ('import','predictions','report')),
  status text not null default 'queued' check(status in ('queued','running','completed','failed','cancelled')),
  idempotency_key text not null,
  fingerprint text not null,
  payload jsonb not null,
  result jsonb,
  error_code text,
  attempts integer not null default 0 check(attempts between 0 and 3),
  lease_until timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique(organization_id,actor,kind,idempotency_key)
);
create index api_jobs_claim on retainiq.api_jobs(created_at,id) where status in ('queued','running');
create index api_jobs_scope on retainiq.api_jobs(organization_id,actor,created_at desc);

create table retainiq.api_reports (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references retainiq.organizations(id),
  actor uuid not null references retainiq.user_profiles(user_id),
  kind text not null check(kind in ('customers','predictions','analytics')),
  format text not null check(format in ('csv','json')),
  content bytea not null,
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default now()+interval '24 hours'
);
create index api_reports_scope on retainiq.api_reports(organization_id,created_at desc);
create index api_reports_expiry on retainiq.api_reports(expires_at);

do $$
declare relation text;
begin
  foreach relation in array array['api_profiles','api_import_reports','api_predictions','api_jobs','api_reports'] loop
    execute format('alter table retainiq.%I enable row level security',relation);
  end loop;
  foreach relation in array array['api_profiles','api_predictions','api_import_reports'] loop
    execute format('grant select, insert on retainiq.%I to authenticated',relation);
    execute format('create policy scoped_read on retainiq.%I for select to authenticated using
      (retainiq_private.member_of(organization_id))',relation);
    execute format('create policy scoped_insert on retainiq.%I for insert to authenticated with check
      (retainiq_private.api_write_allowed(organization_id,array[''owner'',''admin'',''analyst'']))',relation);
  end loop;
  foreach relation in array array['customers','dataset_imports','customer_feature_snapshots','observed_churn_outcomes'] loop
    execute format('grant insert on retainiq.%I to authenticated',relation);
  end loop;
end $$;
create policy api_customer_insert on retainiq.customers for insert to authenticated with check
  (source in ('manual','tenant_csv') and retainiq_private.api_write_allowed(organization_id,array['owner','admin','analyst']));
create policy api_import_insert on retainiq.dataset_imports for insert to authenticated with check
  (dataset='tenant_csv' and retainiq_private.api_write_allowed(organization_id,array['owner','admin','analyst']));
create policy api_snapshot_insert on retainiq.customer_feature_snapshots for insert to authenticated with check
  (retainiq_private.api_write_allowed(organization_id,array['owner','admin','analyst'])
   and exists (select 1 from retainiq.dataset_imports d where d.organization_id=customer_feature_snapshots.organization_id
       and d.id=customer_feature_snapshots.import_id and d.dataset='tenant_csv'));
create policy api_outcome_insert on retainiq.observed_churn_outcomes for insert to authenticated with check
  (retainiq_private.api_write_allowed(organization_id,array['owner','admin','analyst']));
grant update(features,archived_at,updated_at) on retainiq.api_profiles to authenticated;
create policy scoped_update on retainiq.api_profiles for update to authenticated
  using (retainiq_private.api_write_allowed(organization_id,array['owner','admin','analyst']))
  with check (retainiq_private.api_write_allowed(organization_id,array['owner','admin','analyst']));

grant select, insert, update(status,payload,result,error_code,lease_until,updated_at) on retainiq.api_jobs to authenticated;
create policy job_read on retainiq.api_jobs for select to authenticated using
  (retainiq_private.member_of(organization_id)
   and (actor=(select auth.uid()) or retainiq_private.member_of(organization_id,array['owner','admin'])));
create policy job_insert on retainiq.api_jobs for insert to authenticated with check
  (actor=(select auth.uid()) and status='queued' and attempts=0
   and retainiq_private.api_write_allowed(organization_id,array['owner','admin','analyst']));
create policy job_update on retainiq.api_jobs for update to authenticated using
  (retainiq_private.api_write_allowed(organization_id,array['owner','admin','analyst'])
   and (actor=(select auth.uid()) or retainiq_private.member_of(organization_id,array['owner','admin'])))
  with check (retainiq_private.api_write_allowed(organization_id,array['owner','admin','analyst']));

grant select,insert on retainiq.api_reports to authenticated;
create policy report_read on retainiq.api_reports for select to authenticated using
  (expires_at > now() and retainiq_private.api_write_allowed(organization_id,array['owner','admin','analyst'])
   and (actor=(select auth.uid()) or retainiq_private.member_of(organization_id,array['owner','admin'])));
create policy report_insert on retainiq.api_reports for insert to authenticated with check
  (actor=(select auth.uid()) and retainiq_private.api_write_allowed(organization_id,array['owner','admin','analyst']));
grant insert(organization_id,action,details) on retainiq.audit_logs to authenticated;
create policy api_audit_insert on retainiq.audit_logs for insert to authenticated with check
  (action in ('api.customer.create','api.customer.update','api.customer.archive','api.job.enqueue','api.job.cancel',
              'api.job.complete','api.report.download','api.prediction.save')
   and retainiq_private.api_write_allowed(organization_id,array['owner','admin','analyst']));

do $$ begin
  if not exists(select 1 from pg_catalog.pg_roles where rolname='retainiq_job_worker') then
    create role retainiq_job_worker nologin nosuperuser nobypassrls;
  end if;
end $$;
grant usage on schema retainiq_private to retainiq_job_worker;
create function retainiq_private.api_claim_job()
returns table(id uuid, organization_id uuid, actor uuid, kind text, attempts integer, payload jsonb)
language plpgsql security definer set search_path=''
as $$
begin
  -- A crashed worker leaves a lease. Reclaim it at most three times.
  update retainiq.api_jobs j set status='failed',error_code='attempt_limit',payload='{}',
      lease_until=null,updated_at=now()
  where j.id in (select x.id from retainiq.api_jobs x
      where x.status in ('queued','running') and x.attempts>=3 and x.lease_until<=now()
      limit 48 for update skip locked);
  return query
    with candidate as (
      select j.id from retainiq.api_jobs j
      where j.attempts<3 and (j.status='queued' or (j.status='running' and j.lease_until<=now()))
      order by j.created_at,j.id limit 1 for update skip locked
    ), locked as (
      update retainiq.api_jobs j set status='running',attempts=j.attempts+1,
          lease_until=now()+interval '2 minutes',updated_at=now()
      from candidate c where c.id=j.id returning j.*
    )
    select l.id,l.organization_id,l.actor,l.kind,l.attempts,l.payload from locked l;
end
$$;
create function retainiq_private.api_abandon_job(job uuid, attempt integer, retry boolean, reason text)
returns void language sql security definer set search_path=''
as $$
  update retainiq.api_jobs j set
    status=case when retry and attempts<3 then 'queued' else 'failed' end,
    error_code=case when retry and attempts<3 then 'retry_queued' else case when reason ~ '^[a-z0-9_]{1,50}$' then reason else 'processing_failed' end end,
    payload=case when retry and attempts<3 then payload else '{}'::jsonb end,
    lease_until=null,updated_at=now()
  where j.id=job and j.attempts=attempt and j.status='running'
$$;
create function retainiq_private.api_cleanup_reports()
returns void language sql security definer set search_path=''
as $$ delete from retainiq.api_reports r where r.id in (
  select rr.id from retainiq.api_reports rr where rr.expires_at<=now() limit 200
) $$;
revoke all on function retainiq_private.api_claim_job(), retainiq_private.api_abandon_job(uuid,integer,boolean,text),
  retainiq_private.api_cleanup_reports() from public;
grant execute on function retainiq_private.api_claim_job(), retainiq_private.api_abandon_job(uuid,integer,boolean,text),
  retainiq_private.api_cleanup_reports() to retainiq_job_worker;
commit;
