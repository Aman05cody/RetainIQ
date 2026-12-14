begin;
alter table retainiq.user_profiles add column allow_copilot_history boolean not null default true;
grant update (allow_copilot_history) on retainiq.user_profiles to authenticated;
create policy update_own_privacy on retainiq.user_profiles for update to authenticated
  using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
commit;
