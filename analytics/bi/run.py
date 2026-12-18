"""Create the Phase 5 offline customer intelligence bundle from verified inputs."""

import argparse
import hashlib
import hmac
import json
import os
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import joblib
import numpy as np
import pandas as pd

from analytics.bi.business import budget_plan, concentration, grouped, metrics, rank, risk_value, value_tiers
from analytics.bi.contracts import Filters, MapPoint, Scenario
from analytics.bi.customer import Customer360, map_points
from analytics.bi.database import publish
from analytics.bi.segmentation import ClusterBudget, fit_clusters, project
from ml.config import SEED
from ml.dataset import partitions
from ml.inference import InferenceService
from ml.registry import DEFAULT_REGISTRY, ROOT, finalize, load_bundle
from retainiq.analysis.dataset import DATA_DIR, TARGET, SERVICE, load_verified
from retainiq.analysis.features import INPUTS, engineer_features
from retainiq.core.config import Settings
from retainiq.data.pipeline import sha256, write_json

SEGMENT_REGISTRY = ROOT/"artifacts"/"retainiq-segmentation"
PALETTE = ["#087e76","#a63d2e","#315ea8","#8a6620","#694b9a","#397039","#97435b","#457483","#b35a11","#624d47"]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def reference_id(secret, scope, key):
    return hmac.new(secret.encode(), f"{scope}:{key}".encode(), hashlib.sha256).hexdigest()[:24]


def wilson(churned, n):
    p=churned/n
    z=1.959964
    center=(p+z*z/(2*n))/(1+z*z/n)
    half=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [float(max(0,center-half)),float(min(1,center+half))]


def profile_segments(frame):
    portfolio=metrics(frame)
    fields=["tenure_months","monthly_charges","service_count"]
    numeric=frame[fields].astype(float)
    population=numeric.mean()
    deviation=numeric.std()
    descriptions=[]
    for i,(identifier,group) in enumerate(frame.groupby("segment_id")):
        summary=metrics(group)
        choice=group["internet_service"].value_counts()
        primary=str(choice.index[0])
        qualifier="Higher-charge" if summary["charges_mean"] >= portfolio["charges_mean"] else "Lower-charge"
        name=f"{qualifier} · {'no internet' if primary == 'No' else primary}"
        standardized=(group[fields].astype(float).mean()-population)/deviation.replace(0, np.nan)
        centroid=group[["pc1","pc2","pc3"]].mean()
        radius=np.linalg.norm(group[["pc1","pc2","pc3"]].to_numpy()-centroid.to_numpy(),axis=1)
        descriptions.append({
            **summary, "segment_id":identifier, "segment_name":name, "color":PALETTE[i],
            "population_share":len(group)/len(frame), "financial_share":summary["charges_total"]/portfolio["charges_total"],
            "mean_tenure":float(group["tenure_months"].mean()), "median_tenure":float(group["tenure_months"].median()),
            "contracts":{str(k):int(v) for k,v in group["contract"].value_counts().items()},
            "internet_types":{str(k):int(v) for k,v in choice.items()},
            "service_adoption":{field:float(group[field].eq("Yes").mean()) for field in SERVICE},
            "wilson95":wilson(summary["observed_churned"],summary["label_count"]),
            "standardized_profile":standardized.fillna(0).to_dict(),
            "differentiators":standardized.abs().sort_values(ascending=False).index[:3].tolist(),
            "centroid":centroid.to_dict(), "radius_p90_projection":float(np.quantile(radius,.9)),
            "description":f"{primary} is the most common internet category. Mean listed charges are {summary['charges_mean']:.2f} source units.",
        })
    names=[d["segment_name"] for d in descriptions]
    for item in descriptions:
        if names.count(item["segment_name"]) > 1:
            item["segment_name"] += f" ({item['segment_id']})"
    return descriptions


def publish_segmentation(bundle, version, info, registry):
    registry.mkdir(exist_ok=True,parents=True)
    target=registry/version
    if target.exists():
        load_bundle(registry,version)
        return target
    with TemporaryDirectory(dir=registry) as scratch:
        stage=Path(scratch)/version
        stage.mkdir()
        joblib.dump({**bundle,"version":version},stage/"bundle.joblib",compress=3)
        write_json(stage/"segmentation.json",{"version":version,**info})
        return finalize(stage,registry,version)


def exports(folder, frame, report):
    folder.mkdir(parents=True,exist_ok=True)
    slices={
        "customer_profiles":["customer_ref","tenure_months","contract","internet_service",*SERVICE],
        "customer_financials":["customer_ref","monthly_charges","total_charges","currency_code","value_tier","charge_percentile"],
        "benchmark_predictions":["customer_ref","model_version","propensity","risk_category",TARGET],
        "financial_exposure":["customer_ref","segment_id","exposure_proxy","quadrant"],
        "retention_priorities":["customer_ref","segment_id","priority_score","priority_rank","priority_mode","priority_band","risk_category","value_tier"],
        "customer_segments":["customer_ref","segment_id"],
    }
    for name, fields in slices.items():
        frame[fields].sort_values("customer_ref").to_csv(folder/f"{name}.csv",index=False,lineterminator="\n")
    pd.DataFrame(report["profiles"])[["segment_id","segment_name","customers","population_share","mean_tenure",
                    "charges_mean","observed_churn_proportion","propensity_mean","exposure_proxy"]].to_csv(
        folder/"segment_dimension.csv",index=False,lineterminator="\n")
    pd.DataFrame([{"risk_category":label,"ordinal":i} for i,label in enumerate(["low","moderate","high","critical"],1)]
                 ).to_csv(folder/"risk_dimension.csv",index=False,lineterminator="\n")
    pd.DataFrame([{k:v for k,v in report["executive"].items() if not isinstance(v,dict)}]).to_csv(
        folder/"executive_metrics.csv",index=False,lineterminator="\n")
    rows=report["sensitivity"]
    pd.DataFrame(rows).to_csv(folder/"scenario_analysis.csv",index=False,lineterminator="\n")
    return {f.name:sha256(f) for f in sorted(folder.glob("*.csv"))}


def build(model_version, secret, output, registry, budget, scenario, *, dsn=None, import_id=None,
          segmentation_version=None, risk_limit=None, value_limit=None, value_quantiles=(.25,.60,.85), eligibility=Filters()):
    if not secret or len(secret) < 32:
        raise ValueError("Configure RETAINIQ_BI_REFERENCE_KEY with at least 32 characters.")
    if bool(dsn) != bool(import_id):
        raise ValueError("SQL publication needs both DATABASE_URL and an authorized import ID.")
    started=perf_counter()
    service=InferenceService.from_registry(DEFAULT_REGISTRY,model_version)
    parts,lineage=partitions()
    data,_,quality=load_verified()
    train=parts["train"].loc[:,INPUTS]
    reference = None
    if segmentation_version:
        version = segmentation_version
        verified = load_bundle(registry, version)
        artifact = registry / version
        analysis = json.loads((artifact / "segmentation.json").read_text(encoding="utf-8"))
        if analysis.pop("version") != version:
            raise ValueError("Segmentation metadata version mismatch.")
    else:
        bundle,analysis,reference=fit_clusters(train,budget)
        seg_sources={file:sha256(Path(__file__).with_name(file)) for file in ("segmentation.py",)}
        version=digest({"lineage":lineage,"budget":asdict(budget),"code":seg_sources,"seed":SEED,
                        "lock":sha256(ROOT/"backend/uv.lock")})[:16]
        artifact=publish_segmentation(bundle,version,analysis,registry)
        verified=load_bundle(registry,version)


    scope=str(import_id or lineage["source_sha256"])
    frame=data.copy()
    frame["customer_ref"]=[reference_id(secret,scope,key) for key in frame["source_customer_key"]]
    tick=perf_counter()
    projection=project(verified,frame[INPUTS])
    projection_elapsed=perf_counter()-tick
    frame=frame.join(projection)
    sampled=frame[INPUTS].iloc[:256]
    tick=perf_counter()
    for _ in range(6):
        verified["cluster"].predict(verified["preprocessing"].transform(sampled))
    assignment_ms=(perf_counter()-tick)*1000/6
    matrix=verified["preprocessing"].transform(sampled)
    tick=perf_counter()
    for _ in range(25):
        verified["pca"].transform(matrix)
    pca_ms=(perf_counter()-tick)*1000/25

    tick=perf_counter()
    inputs=frame[INPUTS].to_dict("records")
    scored=[row for start in range(0,len(inputs),2048) for row in service.predict_batch(inputs[start:start+2048])]
    if any("error" in row for row in scored):
        raise ValueError("Verified benchmark input failed frozen model validation.")
    frame["propensity"]=[r["churn_probability"] for r in scored]
    frame["risk_category"]=[r["risk_category"] for r in scored]
    frame["prediction_warnings"]=[r["warnings"] for r in scored]
    frame["model_version"]=model_version
    frame["currency_code"]=None
    inference_elapsed=perf_counter()-tick

    tick=perf_counter()
    frame["service_count"]=engineer_features(frame[INPUTS])["service_count"]
    frame["value_tier"],cuts=value_tiers(frame["monthly_charges"],value_quantiles)
    frame["charge_percentile"]=frame["monthly_charges"].rank(method="average",pct=True)
    frame["exposure_proxy"]=frame["monthly_charges"]*frame["propensity"]
    profile=profile_segments(frame)
    frame["segment_name"]=frame["segment_id"].map({r["segment_id"]:r["segment_name"] for r in profile})
    risk=service.bundle["threshold"] if risk_limit is None else risk_limit
    value=cuts[1] if value_limit is None else value_limit
    frame["quadrant"],matrix_summary=risk_value(frame,risk,value)
    frame=rank(frame)
    frame["priority_band"]=np.select([frame["priority_rank"].le(np.ceil(.05*len(frame))),
                                      frame["priority_rank"].le(np.ceil(.20*len(frame)))],
                                     ["first_5_percent","next_15_percent"],default="remaining")
    executive=metrics(frame)
    grouped_exposure={key:grouped(frame,key) for key in ("segment_id","risk_category","contract","value_tier")}
    notable=concentration(frame)
    business_elapsed=perf_counter()-tick
    modes={mode:rank(frame,mode,scenario.capacity if mode=="capacity" else None)[
        ["customer_ref","priority_rank","priority_score","risk_category","value_tier","exposure_proxy","ranking_reason","ranking_scope"]
    ].head(10).to_dict("records") for mode in ("exposure","propensity","protect","balanced","capacity")}
    plan=budget_plan(frame,scenario,eligibility)
    sensitivity=[]
    for cost in sorted({round(scenario.cost*rate,2) for rate in (.5,1.,1.5)}):
        for effect in sorted({round(scenario.effectiveness*rate,6) for rate in (.5,1.,1.5) if scenario.effectiveness*rate<=1}):
            alternative=budget_plan(frame,replace(scenario,cost=cost,effectiveness=effect),eligibility)
            sensitivity.append({**{key:alternative[key] for key in ("selected","spent","net_benefit","roi","budget_utilization")},
                                **alternative["assumptions"]})
    output.mkdir(parents=True,exist_ok=True)
    customer360=Customer360(frame,service,model_version,version)
    eligible=frame.loc[frame[TARGET].eq(False)]
    top=eligible.head(12)["customer_ref"].tolist()
    tick=perf_counter()
    examples=customer360.batch(top,explain=True)
    customer_elapsed=perf_counter()-tick
    example=examples[0]
    case=customer360.what_if(top[0],{"contract":"Two year" if example["subscription"]["contract"]!="Two year" else "Month-to-month"})

    thresholds={"risk":risk,"value":value,"value_quantiles":list(value_quantiles),"value_boundaries":cuts}
    config={"thresholds":thresholds,"priority_mode":"exposure","segmentation_version":version,
            "score_scope":"full_benchmark_includes_model_training_rows"}
    rows_fingerprint=digest(frame[["customer_ref","source_row","propensity","segment_id","quadrant"]].sort_values("source_row").to_dict("records"))
    sql=publish(dsn,import_id,digest({"scope":scope,"data":rows_fingerprint,"config":config}),lineage,model_version,
                version,profile,frame,config) if dsn else {"status":"not_requested"}
    map_sample=map_points(frame)
    payload={"schema_version":"1.0","classification":"pseudonymous_demo_benchmark","model_version":model_version,
             "segmentation_version":version,"prediction_horizon_days":None,"total_customers":len(frame),"sampled":len(map_sample),
             "coordinate_ranges":{col:[float(frame[col].min()),float(frame[col].max())] for col in ("pc1","pc2","pc3")},
             "segments":[{key:item[key] for key in ("segment_id","segment_name","color","centroid","radius_p90_projection","customers")}
                         for item in profile],
             "filter_options":{key:sorted(frame[key].unique().tolist()) for key in (
                 "segment_id","risk_category","contract","value_tier","internet_service")},
             "tenure_bounds":[int(frame["tenure_months"].min()),int(frame["tenure_months"].max())],"points":map_sample}
    write_json(output/"customer_map.json",payload)
    full_projection=output/"customer_projection.csv"
    frame[sorted(MapPoint.__annotations__)].sort_values("customer_ref").to_csv(
        full_projection,index=False,lineterminator="\n")
    write_json(output/"customer_360_examples.json",{"records":examples})
    write_json(output/"what_if_example.json",case)
    report={
        "classification":"computed_benchmark_business_intelligence","dataset":quality["sha256"],"processed_sha256":quality["processed_sha256"],
        "model_version":model_version,"calibration":service.bundle["calibration"], "segmentation_version":version,
        "artifact":str(artifact),"source_scope":config["score_scope"],"clustering":analysis,"profiles":profile,"executive":executive,
        "thresholds":thresholds,"exposure_groups":grouped_exposure,"concentration":notable,"risk_value_matrix":matrix_summary,
        "priority_examples":modes,"scenario":plan,"sensitivity":sensitivity,"sql":sql,
        "projection": {"rows":len(frame),"sample_rows":len(map_sample),"sha256":sha256(full_projection)},
        "performance":{"assignment_256_ms":assignment_ms,"pca_256_ms":pca_ms,
                       "full_projection_ms":projection_elapsed*1000,"batch_scoring_ms":inference_elapsed*1000,
                       "metrics_ms":business_elapsed*1000,"customer_360_12_with_shap_ms":customer_elapsed*1000,
                       "map_bytes":(output/"customer_map.json").stat().st_size,
                       "full_projection_bytes":full_projection.stat().st_size},
    }
    export_hashes=exports(output/"powerbi",frame,report)
    write_json(output/"powerbi"/"manifest.json",{"source_sha256":quality["sha256"],"model_version":model_version,
              "segmentation_version":version,"classification":"pseudonymous_demo","hashes":export_hashes,"sql":sql})
    from analytics.bi.visuals import write_figures
    if reference is not None:
        write_figures(output/"figures",report,frame,map_sample,verified,reference)
    report["performance"]["figure_bytes"]=sum(f.stat().st_size for f in (output/"figures").glob("*"))
    report["performance"]["workflow_seconds"]=perf_counter()-started
    write_json(output/"report.json",report)
    from analytics.bi.reporting import markdown
    (output/"report.md").write_text(markdown(report),encoding="utf-8")
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-version",required=True)
    parser.add_argument("--segmentation-version", help="Use this frozen segmenter without fitting or producing training figures.")
    parser.add_argument("--output",type=Path,default=DATA_DIR/"reports"/"bi")
    parser.add_argument("--registry",type=Path,default=SEGMENT_REGISTRY)
    parser.add_argument("--import-id",default=os.environ.get("RETAINIQ_ANALYSIS_IMPORT_ID"))
    parser.add_argument("--max-clusters",type=int,default=6)
    parser.add_argument("--comparison-rows",type=int,default=900)
    parser.add_argument("--repeats",type=int,default=4)
    parser.add_argument("--budget",type=float,default=1200)
    parser.add_argument("--capacity",type=int,default=100)
    parser.add_argument("--cost",type=float,default=12)
    parser.add_argument("--effectiveness",type=float,default=.15)
    parser.add_argument("--months",type=int,default=6)
    parser.add_argument("--margin",type=float,default=.60)
    parser.add_argument("--monthly-discount",type=float,default=.01)
    parser.add_argument("--monthly-survival",type=float,default=.95)
    parser.add_argument("--min-propensity",type=float,default=.30)
    parser.add_argument("--include-observed-churn",action="store_true")
    parser.add_argument("--eligible-segment",action="append",default=[])
    parser.add_argument("--eligible-contract",action="append",default=[])
    parser.add_argument("--value-quantiles",type=float,nargs=3,default=(.25,.60,.85))
    parser.add_argument("--risk-threshold",type=float)
    parser.add_argument("--value-threshold",type=float)
    args=parser.parse_args()
    dsn=Settings().database_url if args.import_id else None
    report=build(args.model_version,os.environ.get("RETAINIQ_BI_REFERENCE_KEY"),args.output,args.registry,
                 ClusterBudget(args.max_clusters,args.comparison_rows,args.repeats),
                 Scenario(args.budget,args.capacity,args.cost,args.effectiveness,args.months,args.margin,
                          args.monthly_discount,args.monthly_survival,args.min_propensity,not args.include_observed_churn),
                 segmentation_version=args.segmentation_version, dsn=dsn.get_secret_value() if dsn else None,import_id=args.import_id,risk_limit=args.risk_threshold,
                 value_limit=args.value_threshold,value_quantiles=args.value_quantiles,
                 eligibility=Filters(segment=tuple(args.eligible_segment),contract=tuple(args.eligible_contract)))
    print(json.dumps({"output":str(args.output),"segmentation_version":report["segmentation_version"],
                      "sql":report["sql"],"performance":report["performance"]}))


if __name__=="__main__":
    main()
