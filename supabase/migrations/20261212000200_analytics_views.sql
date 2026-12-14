begin;

create view retainiq.bi_customer_dimension with (security_invoker = true) as
select organization_id, id as customer_id
from retainiq.customers;

create view retainiq.bi_subscription_dimension with (security_invoker = true) as
select organization_id, import_id, id as feature_snapshot_id, customer_id,
       gender, senior_citizen, partner, dependents, tenure_months,
       phone_service, multiple_lines, internet_service, online_security,
       online_backup, device_protection, tech_support, streaming_tv, streaming_movies,
       contract, paperless_billing, payment_method, feature_as_of
from retainiq.customer_feature_snapshots;

create view retainiq.bi_customer_financials with (security_invoker = true) as
select organization_id, import_id, id as feature_snapshot_id, customer_id,
       monthly_charges, total_charges, currency_code
from retainiq.customer_feature_snapshots;

create view retainiq.bi_observed_churn with (security_invoker = true) as
select label.organization_id, snapshot.import_id, label.feature_snapshot_id, snapshot.customer_id,
       label.observed_churn, label.observed_at
from retainiq.observed_churn_outcomes as label
join retainiq.customer_feature_snapshots as snapshot
  on (label.organization_id, label.feature_snapshot_id) = (snapshot.organization_id, snapshot.id);

create view retainiq.bi_prediction_fact with (security_invoker = true) as
select prediction.organization_id, snapshot.import_id, prediction.id as prediction_id,
       prediction.feature_snapshot_id, prediction.customer_id,
       prediction.model_version_id, prediction.prediction_as_of,
       prediction.horizon_days, prediction.churn_probability
from retainiq.predictions as prediction
join retainiq.customer_feature_snapshots as snapshot
  on (prediction.organization_id, prediction.customer_id, prediction.feature_snapshot_id)
   = (snapshot.organization_id, snapshot.customer_id, snapshot.id);

create view retainiq.analytics_customer_snapshot with (security_invoker = true) as
select subscription.*, finance.monthly_charges, finance.total_charges, finance.currency_code,
       outcome.observed_churn, outcome.observed_at
from retainiq.bi_subscription_dimension as subscription
join retainiq.bi_customer_financials as finance
  using (organization_id, import_id, feature_snapshot_id, customer_id)
left join retainiq.bi_observed_churn as outcome
  using (organization_id, import_id, feature_snapshot_id, customer_id);

grant select on retainiq.bi_customer_dimension, retainiq.bi_subscription_dimension,
  retainiq.bi_customer_financials, retainiq.bi_observed_churn, retainiq.analytics_customer_snapshot
  to authenticated, retainiq_ingest;
grant select on retainiq.bi_prediction_fact to authenticated, retainiq_ingest;
grant select on retainiq.predictions to retainiq_ingest;
create policy demo_read on retainiq.predictions for select to retainiq_ingest
  using (retainiq_private.demo_operator_of(organization_id));

commit;
