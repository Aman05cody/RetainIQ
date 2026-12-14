begin;
create table retainiq.workspace_dataset_preferences (
  organization_id uuid primary key references retainiq.organizations(id),
  preferred_import_id uuid not null,
  foreign key (organization_id, preferred_import_id)
    references retainiq.dataset_imports(organization_id, id) on delete cascade
);
alter table retainiq.workspace_dataset_preferences enable row level security;
create policy read_dataset_preference on retainiq.workspace_dataset_preferences for select to authenticated
  using (retainiq_private.member_of(organization_id));
grant select on retainiq.workspace_dataset_preferences to authenticated;

create function retainiq_private.set_preferred_import(workspace uuid, preferred uuid)
returns void language plpgsql security definer set search_path = ''
as $$
begin
  perform 1 from retainiq.organizations where id = workspace and kind = 'private' for update;
  if not found or not retainiq_private.member_of(workspace, array['owner','admin']) then
    raise insufficient_privilege;
  end if;
  if preferred is null then
    delete from retainiq.workspace_dataset_preferences where organization_id = workspace;
  else
    if not exists (select 1 from retainiq.dataset_imports where organization_id = workspace and id = preferred) then
      raise insufficient_privilege;
    end if;
    insert into retainiq.workspace_dataset_preferences(organization_id,preferred_import_id)
      values (workspace,preferred) on conflict (organization_id) do update
      set preferred_import_id=excluded.preferred_import_id;
  end if;
  insert into retainiq.audit_logs(organization_id,action,details)
    values (workspace,'preferred_import_updated',jsonb_build_object('actor',auth.uid(),'import_id',preferred));
end;
$$;
revoke all on function retainiq_private.set_preferred_import(uuid,uuid) from public;
grant execute on function retainiq_private.set_preferred_import(uuid,uuid) to authenticated;
commit;
