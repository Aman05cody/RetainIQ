-- psql -v run_id=<authorized Phase 5 run UUID>. Run scope prevents double counting.
select metric_group,group_name,currency_code,customers,observed_churn_proportion,
       propensity_mean,charges_total,exposure_proxy
from retainiq.bi_benchmark_rollups
where run_id=:'run_id'::uuid
order by metric_group,group_name,currency_code;

with ranked as (
  select customer_ref, segment_name, propensity, risk_category, value_tier, priority_rank,
         exposure_proxy, currency_code,
         sum(exposure_proxy) over (
           partition by currency_code order by exposure_proxy desc nulls last, customer_ref
         ) as cumulative_proxy,
         sum(exposure_proxy) over (partition by currency_code) as all_proxy
  from retainiq.bi_benchmark_customer
  where run_id=:'run_id'::uuid
)
select *, cumulative_proxy/nullif(all_proxy,0) as cumulative_proxy_share
from ranked
order by priority_rank;
