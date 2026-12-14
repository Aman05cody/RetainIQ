-- Local-only provisioning. Supply two distinct passwords through the process environment.
\getenv api_password RETAINIQ_API_PASSWORD
\getenv worker_password RETAINIQ_WORKER_PASSWORD
begin;
create role retainiq_local_api login noinherit nosuperuser nobypassrls password :'api_password';
grant authenticated to retainiq_local_api;
create role retainiq_local_worker login noinherit nosuperuser nobypassrls password :'worker_password';
grant authenticated, retainiq_job_worker to retainiq_local_worker;

insert into auth.users (id) values ('b1000000-0000-4000-8000-000000000006');
insert into retainiq.user_profiles (user_id, display_name)
values ('b1000000-0000-4000-8000-000000000006','Read-only benchmark viewer');
insert into retainiq.organization_memberships (organization_id,user_id,role)
values ('b2000000-0000-4000-8000-000000000001','b1000000-0000-4000-8000-000000000006','viewer');
commit;
