begin;
create table retainiq.workspace_retention_defaults (
  organization_id uuid primary key references retainiq.organizations(id),
  budget numeric(15,2) not null check (budget between 0 and 1000000000000),
  capacity integer not null check (capacity between 0 and 1000),
  cost numeric(15,2) not null check (cost between 0 and 1000000000000),
  effect integer not null check (effect between 0 and 100),
  months integer not null check (months between 1 and 120),
  min_risk integer not null check (min_risk between 0 and 100)
);
alter table retainiq.workspace_retention_defaults enable row level security;
create policy read_retention_defaults on retainiq.workspace_retention_defaults for select to authenticated
  using(retainiq_private.member_of(organization_id));
grant select on retainiq.workspace_retention_defaults to authenticated;

create function retainiq_private.save_retention_defaults(
  workspace uuid, plan_budget numeric, plan_capacity integer, plan_cost numeric,
  plan_effect integer, plan_months integer, plan_min_risk integer
)
returns void language plpgsql security definer set search_path = ''
as $$
begin
  perform 1 from retainiq.organizations where id = workspace and kind = 'private' for update;
  if not found or not retainiq_private.member_of(workspace, array['owner','admin']) then
    raise insufficient_privilege;
  end if;
  insert into retainiq.workspace_retention_defaults (organization_id,budget,capacity,cost,effect,months,min_risk)
    values (workspace,plan_budget,plan_capacity,plan_cost,plan_effect,plan_months,plan_min_risk)
  on conflict (organization_id) do update set budget=excluded.budget, capacity=excluded.capacity,
    cost=excluded.cost, effect=excluded.effect, months=excluded.months, min_risk=excluded.min_risk;
  insert into retainiq.audit_logs(organization_id,action,details)
    values (workspace,'retention_defaults_saved',jsonb_build_object('actor',auth.uid()));
end;
$$;
revoke all on function retainiq_private.save_retention_defaults(uuid,numeric,integer,numeric,integer,integer,integer) from public;
grant execute on function retainiq_private.save_retention_defaults(uuid,numeric,integer,numeric,integer,integer,integer) to authenticated;
commit;
