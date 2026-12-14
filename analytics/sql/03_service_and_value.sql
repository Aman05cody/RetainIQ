-- Compare adoption among known eligible accounts. A structural No internet service is ineligible.
select adoption.service,
       count(*) filter (where adoption.status in ('No', 'Yes')) as eligible_customers,
       count(*) filter (where adoption.status = 'Yes') as adopted,
       round(count(*) filter (where adoption.status = 'Yes')::numeric
         / nullif(count(*) filter (where adoption.status in ('No', 'Yes')), 0), 6) as adoption_proportion
from retainiq.analytics_customer_snapshot as snapshot
cross join lateral (values ('phone', phone_service), ('online_security', online_security),
  ('online_backup', online_backup), ('device_protection', device_protection),
  ('tech_support', tech_support), ('streaming_tv', streaming_tv), ('streaming_movies', streaming_movies)
) as adoption(service, status)
where snapshot.import_id = :'import_id'::uuid
group by adoption.service
order by adoption.service;

-- Rank charges within each currency group. percent_rank includes ties at the high-value cutoff.
with ranked as (
  select customer_id, currency_code, monthly_charges, observed_churn,
         dense_rank() over (partition by currency_code order by monthly_charges desc) as charge_rank,
         percent_rank() over (partition by currency_code order by monthly_charges desc) as relative_rank
  from retainiq.analytics_customer_snapshot
  where import_id = :'import_id'::uuid and monthly_charges is not null
)
select customer_id, currency_code, monthly_charges, observed_churn, charge_rank,
       relative_rank <= 0.10 as high_value_by_charges
from ranked
order by currency_code nulls last, charge_rank, customer_id;

-- Aggregate currency peers once, then compare each customer to its group average.
select snapshot.customer_id, snapshot.currency_code, snapshot.monthly_charges
from retainiq.analytics_customer_snapshot as snapshot
join (
  select organization_id, import_id, currency_code, avg(monthly_charges) as average_charge
  from retainiq.bi_customer_financials
  where import_id = :'import_id'::uuid
  group by organization_id, import_id, currency_code
) as peer
  on (peer.organization_id, peer.import_id) = (snapshot.organization_id, snapshot.import_id)
 and peer.currency_code is not distinct from snapshot.currency_code
where snapshot.import_id = :'import_id'::uuid
  and snapshot.monthly_charges > peer.average_charge
order by snapshot.monthly_charges desc, snapshot.customer_id;
