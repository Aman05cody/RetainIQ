begin;

-- Benchmark propensity has an unknown horizon. Keep it separate from timed predictions.
alter table retainiq.customer_feature_snapshots
  add constraint benchmark_snapshot_import_key unique (organization_id, import_id, id);

create table retainiq.bi_runs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null,
  import_id uuid not null,
  model_version_id uuid not null,
  segmentation_version text not null check (segmentation_version ~ '^[a-f0-9]{16}$'),
  run_key text not null check (run_key ~ '^[a-f0-9]{64}$'),
  config jsonb not null check (jsonb_typeof(config) = 'object'),
  created_at timestamptz not null default now(),
  unique (organization_id, id), unique (organization_id, id, import_id),
  unique (organization_id, import_id, run_key),
  foreign key (organization_id, import_id) references retainiq.dataset_imports (organization_id, id),
  foreign key (organization_id, model_version_id) references retainiq.model_versions (organization_id, id)
);

create table retainiq.bi_segments (
  organization_id uuid not null,
  run_id uuid not null,
  segment_id text not null check (segment_id ~ '^S[0-9]{2}$'),
  segment_name text not null,
  primary key (organization_id, run_id, segment_id),
  foreign key (organization_id, run_id) references retainiq.bi_runs(organization_id, id)
);

create table retainiq.bi_benchmark_scores (
  organization_id uuid not null,
  run_id uuid not null,
  import_id uuid not null,
  feature_snapshot_id uuid not null,
  segment_id text not null,
  customer_ref text not null check (customer_ref ~ '^[a-f0-9]{24}$'),
  propensity numeric not null check (propensity between 0 and 1),
  risk_category text not null check (risk_category in ('low','moderate','high','critical')),
  value_tier text not null check (value_tier in ('low','standard','high','premium','unknown')),
  quadrant text not null check (quadrant in ('high_value_high_risk','high_value_low_risk','low_value_high_risk','low_value_low_risk','unknown')),
  priority_rank integer not null check (priority_rank > 0),
  primary key (organization_id, run_id, feature_snapshot_id),
  unique (organization_id, run_id, customer_ref),
  unique (organization_id, run_id, priority_rank),
  foreign key (organization_id, run_id, import_id) references retainiq.bi_runs(organization_id, id, import_id),
  foreign key (organization_id, import_id, feature_snapshot_id)
    references retainiq.customer_feature_snapshots (organization_id, import_id, id),
  foreign key (organization_id, run_id, segment_id) references retainiq.bi_segments (organization_id, run_id, segment_id)
);
create index bi_benchmark_scores_by_import on retainiq.bi_benchmark_scores (organization_id, import_id);
create index bi_runs_latest on retainiq.bi_runs (organization_id, import_id, model_version_id, segmentation_version, created_at desc);

do $$
declare relation text;
begin
  foreach relation in array array['bi_runs', 'bi_segments', 'bi_benchmark_scores'] loop
    execute format('alter table retainiq.%I enable row level security', relation);
    execute format('grant select on retainiq.%I to authenticated', relation);
    execute format('create policy member_read on retainiq.%I for select to authenticated
      using (retainiq_private.member_of(organization_id))', relation);
    execute format('grant select, insert on retainiq.%I to retainiq_ingest', relation);
    execute format('create policy demo_read on retainiq.%I for select to retainiq_ingest
      using (retainiq_private.demo_operator_of(organization_id))', relation);
    execute format('create policy demo_insert on retainiq.%I for insert to retainiq_ingest
      with check (retainiq_private.demo_operator_of(organization_id))', relation);
  end loop;
end $$;

grant select, insert on retainiq.model_versions to retainiq_ingest;
create policy demo_benchmark_read on retainiq.model_versions for select to retainiq_ingest
  using (retainiq_private.demo_operator_of(organization_id) and name = 'IBM Telco benchmark propensity');
create policy demo_benchmark_insert on retainiq.model_versions for insert to retainiq_ingest
  with check (retainiq_private.demo_operator_of(organization_id) and name = 'IBM Telco benchmark propensity'
              and version ~ '^[a-f0-9]{16}$');

-- Newest eligible run for each explicit import and model/segmentation pair.
-- Consumers always select a run ID before aggregating across customers.
create view retainiq.bi_latest_runs with (security_invoker = true) as
select distinct on (organization_id, import_id, model_version_id, segmentation_version) *
from retainiq.bi_runs
order by organization_id, import_id, model_version_id, segmentation_version, created_at desc, id desc;

create view retainiq.bi_benchmark_customer with (security_invoker = true) as
select scores.*, segments.segment_name, snapshot.customer_id, snapshot.contract, snapshot.internet_service,
       snapshot.tenure_months, snapshot.monthly_charges, snapshot.currency_code, snapshot.observed_churn,
       scores.propensity * snapshot.monthly_charges as exposure_proxy
from retainiq.bi_benchmark_scores scores
join retainiq.bi_segments segments using (organization_id, run_id, segment_id)
join retainiq.analytics_customer_snapshot snapshot
  on (scores.organization_id,scores.import_id,scores.feature_snapshot_id)
   = (snapshot.organization_id,snapshot.import_id,snapshot.feature_snapshot_id);

create view retainiq.bi_benchmark_rollups with (security_invoker = true) as
select organization_id, run_id, currency_code,
       case when grouping(segment_id)=0 then 'segment' when grouping(risk_category)=0 then 'risk'
            when grouping(contract)=0 then 'contract' when grouping(value_tier)=0 then 'value'
            when grouping(quadrant)=0 then 'quadrant' else 'portfolio' end as metric_group,
       coalesce(segment_id, risk_category, contract, value_tier, quadrant, 'all') as group_name,
       count(*) as customers, count(observed_churn) as label_count,
       count(*) filter (where observed_churn) as observed_churned,
       avg(observed_churn::integer) as observed_churn_proportion,
       avg(propensity) as propensity_mean, count(monthly_charges) as charges_count,
       coalesce(sum(monthly_charges),0) as charges_total, coalesce(sum(exposure_proxy),0) as exposure_proxy
from retainiq.bi_benchmark_customer
group by organization_id, run_id, currency_code, grouping sets ((), (segment_id), (risk_category), (contract), (value_tier), (quadrant));

grant select on retainiq.bi_latest_runs, retainiq.bi_benchmark_customer, retainiq.bi_benchmark_rollups
  to authenticated, retainiq_ingest;

commit;
