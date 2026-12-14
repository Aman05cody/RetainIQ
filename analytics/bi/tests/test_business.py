"""Constructed BI records and model stub are synthetic tests only."""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from analytics.bi.business import (budget_plan, customer_value, exposure, metrics, rank, risk_value,
                                   scenario_factor, select, value_tiers)
from analytics.bi.contracts import Filters, Scenario
from analytics.bi.customer import Customer360, map_points
from analytics.bi.run import exports, profile_segments, publish_segmentation, reference_id
from analytics.bi.segmentation import ClusterBudget, fit_clusters, project, project_customer
from ml.registry import load_bundle
from retainiq.analysis.dataset import TARGET
from retainiq.analysis.features import INPUTS
from retainiq.data.pipeline import INTERNET_ADDONS


def subscription(n):
    return {
        "tenure_months": 3+n%5 if n%2 else 48+n%12,
        "monthly_charges": 30+n%7 if n%2 else 95+n%13,
        "contract": "Month-to-month" if n%2 else "Two year", "phone_service": "Yes",
        "multiple_lines": "No", "internet_service": "DSL" if n%2 else "Fiber optic",
        **{field: "No" if n%2 else "Yes" for field in INTERNET_ADDONS},
    }


@pytest.fixture
def cohort():
    rows = []
    for i in range(8):
        propensity = .1+i*.1
        row=subscription(i)
        rows.append({**row,"customer_ref":f"ref-{i}","propensity":propensity,"source_row":i+1,
                     "priority_rank":i+1,"priority_score":propensity,"priority_mode":"exposure",
                     "risk_category":"high" if propensity>.5 else "low","value_tier":"premium" if i%2==0 else "low",
                     "exposure_proxy":exposure(propensity,row["monthly_charges"]),
                     "segment_id": "S01" if i%2 else "S02","segment_name":"synthetic segment",
                     "model_version":"test","currency_code":None,"service_count":i%5,
                     "charge_percentile":(i+1)/8,"priority_band":"remaining",
                     "pc1":i,"pc2":0,"pc3":0,"total_charges":None,"ranking_reason":"test",
                     "prediction_warnings":[], "quadrant":"unknown",TARGET:bool(i==7)})
    return pd.DataFrame(rows)


def test_clustering_reference_reproducibility_pca_and_registry(tmp_path):
    raw=pd.DataFrame([subscription(i) for i in range(125)])
    usable=raw.assign(**{TARGET:True,"gender":"excluded","customer_id":"excluded"})
    config=ClusterBudget(4,100,2)
    a,info,_=fit_clusters(raw,config)
    b,info2,_=fit_clusters(usable,config)
    assert info["selected"] == info2["selected"]
    pd.testing.assert_frame_equal(project(a,raw),project(b,raw))
    assert 0 < sum(info["pca_ratio"][:3]) <= 1.000000001
    folder=publish_segmentation(a,"abcdef1234567890",info,tmp_path)
    assert folder.exists()
    bundle=load_bundle(tmp_path,folder.name)
    sample=project_customer(bundle,subscription(2))
    full=project(bundle,raw).iloc[2]
    assert sample["pc1"]==pytest.approx(full["pc1"])
    assert sample["segment_id"]==full["segment_id"]
    unknown=project_customer(bundle,{**subscription(2),"contract":"unknown","monthly_charges":None})
    assert np.isfinite(unknown["pc1"]) and unknown["warnings"]
    with pytest.raises(ValueError):
        project_customer(bundle,{**subscription(2),"internet_service":"No"})


def test_value_financials_and_empty_quadrants(cohort):
    charges=pd.Series([10,20,30,40,50,np.nan])
    tiers,cuts=value_tiers(charges,quantiles=(.25,.50,.75))
    assert cuts==[20,30,40] and tiers.tolist()==["low","standard","high","premium","premium","unknown"]
    assert exposure(.2,100)==20 and exposure(.2,None) is None
    with pytest.raises(ValueError):
        exposure(1.1,10)
    summary=metrics(cohort)
    assert summary["observed_churned"]==1
    assert summary["exposure_proxy"]==pytest.approx((cohort["propensity"]*cohort["monthly_charges"]).sum())
    _, matrix=risk_value(cohort,.5,60)
    assert len(matrix)==5 and sum(x["customers"] for x in matrix)==len(cohort)
    assert metrics(cohort.iloc[:0])["observed_churn_proportion"] is None
    assert metrics(cohort.iloc[:0])["charges_total"]==0


def test_ranking_filtering_and_sample_are_stable(cohort):
    assert rank(cohort,"propensity").iloc[0]["customer_ref"]=="ref-7"
    actual=rank(cohort,"exposure")["customer_ref"].tolist()
    assert actual==rank(cohort.iloc[::-1],"exposure")["customer_ref"].tolist()
    assert rank(cohort,"protect").iloc[0]["value_tier"]=="premium"
    assert len(rank(cohort,"balanced")) == len(cohort)
    assert len(rank(cohort,"capacity",2))==2
    assert len(select(cohort,Filters(segment=("S01",))))==4
    assert map_points(cohort,limit=3)==map_points(cohort.iloc[::-1],limit=3)
    assert all("source_customer_key" not in item for item in map_points(cohort))
    assert reference_id("test", "a", "id") != reference_id("test", "b", "id")


def test_budget_capacity_scenario_and_ties(cohort):
    settings=Scenario(budget=20,capacity=3,cost=10,effectiveness=.8,months=2,margin=1,
                      monthly_survival=1,monthly_discount=0,min_propensity=0)
    assert scenario_factor(settings)==2
    assert customer_value(50,settings)==100
    plan=budget_plan(cohort,settings)
    assert plan["eligible"]==7 and plan["selected"]==2 and plan["spent"]==20
    assert plan["roi"]==pytest.approx(plan["net_benefit"]/20)
    assert budget_plan(cohort,replace(settings,capacity=1))["selected"]==1
    assert budget_plan(cohort,replace(settings,cost=0))["roi"] is None
    assert budget_plan(cohort,replace(settings,effectiveness=0))["selected"]==0
    with pytest.raises(ValueError):
        Scenario(cost=.001)


def test_customer_360_example_predictions_and_exports(cohort,tmp_path):
    class SyntheticInference:
        def predict_batch(self, rows, explain):
            return [{"churn_probability":.6,"risk_category":"high","warnings":[],
                     "explanation":{"positive":[{"feature":"internet_service","value":.2}],"scale":"raw_log_odds"}} for _ in rows]

        def simulate(self, row, updates):
            if "gender" in updates:
                return {"error":{"code":"invalid_scenario"}}
            return {"original":{"churn_probability":.6,"risk_category":"high",
                                "explanation":{"all_contributions":{"tenure":.1}}},
                    "modified":{"churn_probability":.4,"risk_category":"moderate",
                                "explanation":{"all_contributions":{"tenure":.2}}},
                    "warnings":[],"scope":"model_sensitivity_without_causal_validation"}
    customer=Customer360(cohort,SyntheticInference(),"test","test")
    row,missing=customer.batch(["ref-0","absent"])
    assert row["customer_ref"]=="ref-0" and row["financials"]["currency_code"] is None
    assert row["recommendation"]["human_review_required"]
    assert missing["error"]["code"]=="not_found"
    scenario=customer.what_if("ref-0",{"monthly_charges":50})
    assert scenario["modified"]["exposure_proxy"]==20
    assert scenario["contribution_delta_raw_scale"]["tenure"]==pytest.approx(.1)
    assert customer.what_if("ref-0",{"gender":"protected"})["error"]["code"]=="invalid_scenario"
    profiles=profile_segments(cohort)
    assert sum(item["customers"] for item in profiles)==8
    assert len({r["segment_id"] for r in profiles})==2
    hashes=exports(tmp_path,cohort,{"profiles":profiles,"executive":metrics(cohort),"sensitivity":[{"selected":0}]})
    assert len(hashes)==10
    assert "customer_ref" in pd.read_csv(tmp_path/"customer_profiles.csv")
