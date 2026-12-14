begin;

do $$
begin
  if not exists (select 1 from pg_catalog.pg_roles where rolname = 'retainiq_billing_worker') then
    create role retainiq_billing_worker nologin nosuperuser nobypassrls;
  end if;
end
$$;

grant usage on schema retainiq_private to retainiq_billing_worker;

create table retainiq.billing_test_subscriptions (
  subscription_id text primary key check (subscription_id ~ '^sub_[A-Za-z0-9]+$'),
  organization_id uuid not null references retainiq.organizations(id),
  customer_id text not null check (customer_id ~ '^cus_[A-Za-z0-9]+$'),
  status text not null check (status in (
    'incomplete', 'incomplete_expired', 'trialing', 'active', 'past_due', 'canceled', 'unpaid', 'paused'
  )),
  event_created bigint not null check (event_created > 0),
  updated_at timestamptz not null default now()
);
create index test_subscription_by_org on retainiq.billing_test_subscriptions (organization_id);
alter table retainiq.billing_test_subscriptions enable row level security;
create policy scoped_test_billing on retainiq.billing_test_subscriptions for select to authenticated
  using (retainiq_private.member_of(organization_id, array['owner','admin']));
grant select on retainiq.billing_test_subscriptions to authenticated;

create table retainiq_private.stripe_test_events (
  event_id text primary key check (event_id ~ '^evt_[A-Za-z0-9]+$'),
  received_at timestamptz not null default now()
);
alter table retainiq_private.stripe_test_events enable row level security;

-- This entry point is usable only by the dedicated webhook database identity.
create function retainiq_private.sync_stripe_test_subscription(
  event_ref text, event_time bigint, subscription text, workspace uuid, customer text, state text
)
returns boolean language plpgsql security definer set search_path = ''
as $$
begin
  perform 1 from retainiq.organizations where id = workspace and kind = 'private' for update;
  if not found then raise insufficient_privilege; end if;
  if exists (select 1 from retainiq.billing_test_subscriptions
    where subscription_id = subscription and (organization_id <> workspace or customer_id <> customer))
  then raise insufficient_privilege;
  end if;
  insert into retainiq_private.stripe_test_events (event_id) values (event_ref)
    on conflict do nothing;
  if not found then return false; end if;
  insert into retainiq.billing_test_subscriptions(subscription_id, organization_id, customer_id, status, event_created)
    values (subscription, workspace, customer, state, event_time)
    on conflict (subscription_id) do update set
      status = excluded.status, event_created = excluded.event_created, updated_at = now()
    where retainiq.billing_test_subscriptions.organization_id = excluded.organization_id
      and retainiq.billing_test_subscriptions.customer_id = excluded.customer_id
      and (retainiq.billing_test_subscriptions.event_created < excluded.event_created
           or (retainiq.billing_test_subscriptions.event_created = excluded.event_created
               and excluded.status = 'canceled'));
  return true;
end;
$$;

revoke all on function retainiq_private.sync_stripe_test_subscription(text,bigint,text,uuid,text,text) from public;
grant execute on function retainiq_private.sync_stripe_test_subscription(text,bigint,text,uuid,text,text) to retainiq_billing_worker;

create function retainiq_private.has_test_subscription(workspace uuid)
returns boolean language sql stable security definer set search_path = ''
as $$
  select retainiq_private.member_of(workspace)
    and exists (select from retainiq.billing_test_subscriptions
      where organization_id = workspace and status in ('active', 'trialing'));
$$;
revoke all on function retainiq_private.has_test_subscription(uuid) from public;
grant execute on function retainiq_private.has_test_subscription(uuid) to authenticated;

commit;
