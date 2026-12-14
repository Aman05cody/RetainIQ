-- Run with psql -v import_id=<verified UUID>. RLS also enforces organization membership.
select count(*) as total_customers,
       count(*) filter (where observed_churn = false) as active_proxy,
       count(*) filter (where observed_churn = true) as observed_churned,
       count(*) filter (where observed_churn is null) as unknown_outcome,
       round(avg(observed_churn::integer), 6) as observed_churn_proportion
from retainiq.analytics_customer_snapshot
where import_id = :'import_id'::uuid;

-- Preserve currency groups. NULL denotes unspecified source charge units.
select currency_code,
       count(monthly_charges) as customers_with_monthly_charges,
       round(avg(monthly_charges), 2) as avg_monthly_charges,
       percentile_cont(array[0.25, 0.50, 0.75]) within group (order by monthly_charges) as charge_quartiles,
       sum(monthly_charges) filter (where observed_churn) as monthly_charges_linked_to_observed_churn
from retainiq.analytics_customer_snapshot
where import_id = :'import_id'::uuid
group by currency_code
order by currency_code nulls last;
