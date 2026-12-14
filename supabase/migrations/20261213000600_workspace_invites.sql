begin;

create table retainiq_private.workspace_invites (
  token_hash text primary key check (token_hash ~ '^[0-9a-f]{64}$'),
  organization_id uuid not null references retainiq.organizations(id),
  email text not null check (length(email) between 3 and 254),
  role text not null check (role in ('admin', 'analyst', 'viewer')),
  expires_at timestamptz not null,
  consumed_at timestamptz,
  invited_by uuid not null references retainiq.user_profiles(user_id)
);
alter table retainiq_private.workspace_invites enable row level security;
revoke all on table retainiq_private.workspace_invites from authenticated, public;

create function retainiq_private.issue_invite(workspace uuid, address text, member_role text, digest text)
returns timestamptz language plpgsql security definer set search_path = ''
as $$
declare
  actor uuid := auth.uid();
  expires timestamptz := now() + interval '48 hours';
begin
  if address is null or not position('@' in address) > 1 or length(address) > 254
    or digest is null or digest !~ '^[0-9a-f]{64}$'
    or member_role is null or member_role not in ('admin', 'analyst', 'viewer')
  then raise check_violation;
  end if;
  perform 1 from retainiq.organizations where id = workspace and kind = 'private' for update;
  if not found or not retainiq_private.member_of(workspace,
    case when member_role = 'admin' then array['owner'] else array['owner', 'admin'] end)
  then raise insufficient_privilege;
  end if;

  insert into retainiq_private.workspace_invites(token_hash, organization_id, email, role, expires_at, invited_by)
    values (digest, workspace, lower(btrim(address)), member_role, expires, actor);
  insert into retainiq.audit_logs(organization_id, action, details)
    values (workspace, 'invite_issued', jsonb_build_object('actor', actor, 'role', member_role));
  return expires;
end;
$$;

create function retainiq_private.accept_invite(digest text)
returns uuid language plpgsql security definer set search_path = ''
as $$
declare
  actor uuid := auth.uid();
  recipient text;
  invite retainiq_private.workspace_invites%rowtype;
  workspace uuid;
begin
  select lower(btrim(email)) into recipient from auth.users
    where id = actor and email_confirmed_at is not null;
  if recipient is null then raise insufficient_privilege; end if;
  select organization_id into workspace from retainiq_private.workspace_invites where token_hash = digest;
  perform 1 from retainiq.organizations where id = workspace and kind = 'private' for update;
  if not found then raise insufficient_privilege; end if;
  select * into invite from retainiq_private.workspace_invites
    where token_hash = digest and email = recipient and consumed_at is null and expires_at > now()
    for update;
  if not found or not exists (
    select 1 from retainiq.organization_memberships m where m.organization_id = workspace and m.active
      and m.user_id = invite.invited_by
      and (m.role = 'owner' or (m.role = 'admin' and invite.role in ('analyst', 'viewer')))
  ) then raise insufficient_privilege; end if;

  insert into retainiq.user_profiles(user_id) values (actor) on conflict do nothing;
  insert into retainiq.organization_memberships(organization_id, user_id, role)
    values (workspace, actor, invite.role) on conflict do nothing;
  if not exists (
    select 1 from retainiq.organization_memberships where organization_id = workspace
      and user_id = actor and active
  ) then raise insufficient_privilege; end if;
  update retainiq_private.workspace_invites set consumed_at = now() where token_hash = digest;
  insert into retainiq.audit_logs(organization_id, action, details)
    values (workspace, 'invite_accepted', jsonb_build_object('actor', actor));
  return workspace;
end;
$$;

revoke all on function retainiq_private.issue_invite(uuid,text,text,text),
  retainiq_private.accept_invite(text) from public;
grant execute on function retainiq_private.issue_invite(uuid,text,text,text),
  retainiq_private.accept_invite(text) to authenticated;
commit;
