begin;

-- Bootstrap a private workspace atomically for the signed-in actor.
create function retainiq_private.create_workspace(workspace_name text)
returns uuid language plpgsql security definer set search_path = ''
as $$
declare
  actor uuid := auth.uid();
  workspace uuid;
begin
  if actor is null then
    raise insufficient_privilege;
  end if;
  if workspace_name is null or length(btrim(workspace_name)) not between 2 and 100 then
    raise check_violation;
  end if;
  insert into retainiq.user_profiles(user_id) values (actor) on conflict do nothing;
  insert into retainiq.organizations(name, kind)
    values (btrim(workspace_name), 'private') returning id into workspace;
  insert into retainiq.organization_memberships(organization_id, user_id, role)
    values (workspace, actor, 'owner');
  insert into retainiq.audit_logs(organization_id, action, details)
    values (workspace, 'workspace_created', jsonb_build_object('actor', actor));
  return workspace;
end;
$$;

create function retainiq_private.update_profile(profile_name text)
returns text language plpgsql security definer set search_path = ''
as $$
declare actor uuid := auth.uid();
begin
  if actor is null then raise insufficient_privilege; end if;
  if profile_name is null or length(btrim(profile_name)) not between 1 and 100 then
    raise check_violation;
  end if;
  insert into retainiq.user_profiles(user_id, display_name) values (actor, btrim(profile_name))
    on conflict (user_id) do update set display_name = excluded.display_name;
  return btrim(profile_name);
end;
$$;

create function retainiq_private.rename_workspace(workspace uuid, workspace_name text)
returns void language plpgsql security definer set search_path = ''
as $$
declare actor uuid := auth.uid();
begin
  if workspace_name is null or length(btrim(workspace_name)) not between 2 and 100 then
    raise check_violation;
  end if;
  perform 1 from retainiq.organizations where id = workspace and kind = 'private' for update;
  if not found or not retainiq_private.member_of(workspace, array['owner', 'admin']) then
    raise insufficient_privilege;
  end if;
  update retainiq.organizations set name = btrim(workspace_name) where id = workspace;
  insert into retainiq.audit_logs(organization_id, action, details)
    values (workspace, 'workspace_renamed', jsonb_build_object('actor', actor));
end;
$$;

-- All membership writes lock the private organization before inspecting current roles.
-- Owners are immutable here. Administrators can only administer analysts and viewers.
create function retainiq_private.change_workspace_member(
  workspace uuid, member uuid, next_role text, next_active boolean
)
returns void language plpgsql security definer set search_path = ''
as $$
declare
  actor uuid := auth.uid();
  actor_role text;
  previous_role text;
begin
  if next_active is null or next_role is null or next_role not in ('admin', 'analyst', 'viewer') then
    raise check_violation;
  end if;
  perform 1 from retainiq.organizations where id = workspace and kind = 'private' for update;
  if not found then raise insufficient_privilege; end if;
  select role into actor_role from retainiq.organization_memberships
    where organization_id = workspace and user_id = actor and active;
  select role into previous_role from retainiq.organization_memberships
    where organization_id = workspace and user_id = member;
  if actor_role is null or actor_role not in ('owner', 'admin')
    or member is null or actor = member or previous_role is null or previous_role = 'owner'
    or (actor_role = 'admin' and (previous_role = 'admin' or next_role = 'admin'))
  then raise insufficient_privilege;
  end if;
  update retainiq.organization_memberships set role = next_role, active = next_active
    where organization_id = workspace and user_id = member;
  insert into retainiq.audit_logs(organization_id, action, details)
    values (workspace, 'membership_changed', jsonb_build_object(
      'actor', actor, 'member', member, 'previous_role', previous_role, 'role', next_role, 'active', next_active));
end;
$$;

revoke all on function retainiq_private.create_workspace(text),
  retainiq_private.update_profile(text), retainiq_private.rename_workspace(uuid, text),
  retainiq_private.change_workspace_member(uuid, uuid, text, boolean) from public;
grant execute on function retainiq_private.create_workspace(text),
  retainiq_private.update_profile(text), retainiq_private.rename_workspace(uuid, text),
  retainiq_private.change_workspace_member(uuid, uuid, text, boolean) to authenticated;

commit;
