-- Local developer provisioning with no customer seed data or persistent credentials.
-- Run once as the local database administrator after migrations.
begin;
create role retainiq_local_etl login in role retainiq_ingest nosuperuser nobypassrls;
insert into auth.users (id) values ('b1000000-0000-4000-8000-000000000001');
insert into retainiq.user_profiles (user_id, display_name)
values ('b1000000-0000-4000-8000-000000000001', 'Local benchmark operator');
insert into retainiq.organizations (id, name, kind)
values ('b2000000-0000-4000-8000-000000000001', 'IBM Telco Benchmark', 'demo');
insert into retainiq.organization_memberships (organization_id, user_id, role)
values ('b2000000-0000-4000-8000-000000000001', 'b1000000-0000-4000-8000-000000000001', 'analyst');
insert into retainiq_private.import_operators (login_role, organization_id, user_id)
values ('retainiq_local_etl', 'b2000000-0000-4000-8000-000000000001', 'b1000000-0000-4000-8000-000000000001');
commit;
