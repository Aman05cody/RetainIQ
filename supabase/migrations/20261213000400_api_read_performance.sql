begin;

-- Resolve the same active membership predicate once per statement. A set-valued
-- subquery lets the planner reuse membership results while retaining table RLS.
create function retainiq_private.active_organizations()
returns setof uuid language sql stable security definer set search_path = ''
as $$
    select m.organization_id
    from retainiq.organization_memberships m
    where m.user_id = (select auth.uid()) and m.active
$$;
revoke all on function retainiq_private.active_organizations() from public;
grant execute on function retainiq_private.active_organizations() to authenticated;

do $$
declare relation text;
begin
    foreach relation in array array['customers','customer_feature_snapshots',
      'observed_churn_outcomes','dataset_imports','model_versions','bi_runs',
      'bi_segments','bi_benchmark_scores'] loop
        execute format('alter policy member_read on retainiq.%I
          using (organization_id in (select retainiq_private.active_organizations()))', relation);
    end loop;
    foreach relation in array array['api_profiles','api_predictions','api_import_reports'] loop
        execute format('alter policy scoped_read on retainiq.%I
          using (organization_id in (select retainiq_private.active_organizations()))', relation);
    end loop;
end $$;

commit;
