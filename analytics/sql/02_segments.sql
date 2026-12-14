-- Contract, tenure, and subscription attributes share the observed-label denominator.
select contract, count(*) as customers, count(observed_churn) as labeled_customers,
       round(avg(observed_churn::integer), 6) as observed_churn_proportion
from retainiq.analytics_customer_snapshot
where import_id = :'import_id'::uuid
group by contract
order by customers desc, contract;

with scoped as (
  select observed_churn,
         case when tenure_months < 12 then '00–11'
              when tenure_months < 24 then '12–23'
              when tenure_months < 48 then '24–47'
              else '48+' end as tenure_band
  from retainiq.analytics_customer_snapshot
  where import_id = :'import_id'::uuid
)
select tenure_band, count(*) as customers, count(observed_churn) as labeled_customers,
       round(avg(observed_churn::integer), 6) as observed_churn_proportion
from scoped
group by tenure_band
order by tenure_band;

select internet_service, paperless_billing, count(*) as customers,
       count(observed_churn) as labeled_customers,
       round(avg(observed_churn::integer), 6) as observed_churn_proportion
from retainiq.analytics_customer_snapshot
where import_id = :'import_id'::uuid
group by internet_service, paperless_billing
having count(*) >= 10
order by customers desc, internet_service, paperless_billing;

select gender, senior_citizen, count(*) as customers,
       count(observed_churn) as labeled_customers,
       round(avg(observed_churn::integer), 6) as observed_churn_proportion
from retainiq.analytics_customer_snapshot
where import_id = :'import_id'::uuid
group by gender, senior_citizen
having count(*) >= 10
order by gender, senior_citizen;
