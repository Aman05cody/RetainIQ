"""Publication exports and aggregate explorer files."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import seaborn as sns
from scipy.cluster.hierarchy import dendrogram
from sklearn.metrics import silhouette_samples

from retainiq.analysis.visuals import COLORS


def write_figures(folder: Path, report, frame, points, segmentation, reference):
    folder.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", rc={"figure.facecolor":COLORS["paper"], "axes.facecolor":COLORS["paper"]})
    palette={item["segment_id"]:item["color"] for item in report["profiles"]}

    def plot(name, title, x=None, y=None):
        fig, ax = plt.subplots(figsize=(7.4,4.5), layout="constrained")
        ax.set(title=title, xlabel=x or "", ylabel=y or "")
        return fig, ax

    def save(fig, name):
        fig.savefig(folder/f"{name}.png",dpi=160)
        plt.close(fig)

    choices=[row for row in report["clustering"]["comparison"] if row["family"]=="kmeans"]
    _,sample,tree=reference
    fig,ax=plot("elbow","K-Means reference-cohort inertia","Clusters","Within-cluster squared distance")
    ax.plot([r["clusters"] for r in choices],[r["inertia"] for r in choices],"o-",color=COLORS["retained"])
    ax.axvline(segmentation["cluster"].n_clusters,color=COLORS["churn"],ls=":")
    save(fig,"elbow")

    fig,ax=plot("silhouette","Selected silhouette by segment · common reference sample","Silhouette","Sample customers")
    labels=segmentation["cluster"].predict(sample)
    score=silhouette_samples(sample,labels)
    offset=0
    for label in np.unique(labels):
        values=np.sort(score[labels==label])
        ax.barh(np.arange(offset,offset+len(values)),values,height=1,color=palette[segmentation["mapping"][int(label)]])
        offset+=len(values)+8
    ax.axvline(score.mean(),ls=":",color="black")
    save(fig,"silhouette")
    fig,ax=plot("dendrogram","Ward dendrogram · sampled reference customers","Merged leaves","Linkage distance")
    dendrogram(tree,truncate_mode="lastp",p=20,ax=ax,no_labels=True)
    save(fig,"dendrogram")

    ids=list(palette)
    profiles=report["profiles"]
    fig,ax=plot("sizes","Benchmark customer counts by segment","Segment","Customers")
    ax.bar(ids,[r["customers"] for r in profiles],color=list(palette.values()))
    save(fig,"segment_sizes")
    fig,ax=plot("profiles","Relative segment profile · standardized means","Feature","Segment")
    profile=pd.DataFrame([r["standardized_profile"] for r in profiles],index=ids)
    sns.heatmap(profile,annot=True,fmt=".2f",cmap="vlag",center=0,ax=ax)
    ax.tick_params(axis="x",rotation=20)
    save(fig,"segment_profiles")

    fig,ax=plot("variance","PCA explained variance · reference cohort","Component","Variance share")
    variance=np.asarray(report["clustering"]["pca_ratio"])
    seq=np.arange(1,len(variance)+1)
    ax.bar(seq,variance,color=COLORS["retained"],label="Individual")
    ax.plot(seq,np.cumsum(variance),color=COLORS["churn"],label="Cumulative")
    ax.legend()
    save(fig,"pca_explained")
    fig,ax=plot("loadings","PCA eigenvector coefficients","Weighted input dimension","Component")
    sns.heatmap(pd.DataFrame(report["clustering"]["loading_vectors"],columns=report["clustering"]["loading_fields"],
                            index=["PC1","PC2","PC3"]),cmap="vlag",center=0,ax=ax)
    ax.tick_params(axis="x",labelrotation=75,labelsize=7)
    save(fig,"pca_loadings")

    map_sample=pd.DataFrame(points)
    fig,ax=plot("pca","Customer map sample · first two PCs","PC1","PC2")
    sns.scatterplot(data=map_sample,x="pc1",y="pc2",hue="segment_id",palette=palette,alpha=.55,s=16,ax=ax)
    save(fig,"pca_2d")
    plotly=px.scatter_3d(map_sample,x="pc1",y="pc2",z="pc3",color="segment_id",color_discrete_map=palette,
                         hover_data=["segment_name","risk_category","tenure_months","monthly_charges"],
                         title="RetainIQ benchmark customer map",template="plotly_white")
    plotly.update_traces(marker={"size":3,"opacity":.64})
    plotly.write_html(folder/"pca_3d.html",div_id="retainiq-pca-map")

    fig,ax=plot("value","Distribution of listed monthly charges","Source charge units","Customers")
    sns.histplot(data=frame,x="monthly_charges",hue="value_tier",multiple="stack",bins=27,ax=ax)
    save(fig,"customer_value")
    fig,ax=plot("matrix","Risk–value matrix · benchmark score and charges","Benchmark propensity","Listed monthly source charge units")
    sns.scatterplot(data=map_sample,x="propensity",y="monthly_charges",hue="segment_id",palette=palette,
                    alpha=.45,s=14,ax=ax)
    ax.axvline(report["thresholds"]["risk"],ls="--",color=COLORS["churn"])
    ax.axhline(report["thresholds"]["value"],ls="--",color=COLORS["churn"])
    ax.set_xlim(0,1)
    save(fig,"risk_value")
    fig,ax=plot("exposure","Weighted listed charges by segment","Segment","Exposure proxy · source units")
    ax.bar(ids,[r["exposure_proxy"] for r in profiles],color=list(palette.values()))
    save(fig,"segment_exposure")
    fig,ax=plot("concentration","Concentration of weighted listed charges","Customer share, highest proxy first","Cumulative proxy share")
    values=np.sort(frame["exposure_proxy"].dropna())[::-1]
    ax.plot(np.arange(1,len(values)+1)/len(values),np.cumsum(values)/values.sum(),color=COLORS["retained"])
    ax.plot([0,1],[0,1],"--",color="gray")
    ax.axvline(.2,ls=":",color=COLORS["churn"])
    save(fig,"exposure_concentration")
    fig,ax=plot("priority","Default review priority distribution","Score · exposure proxy","Customers")
    sns.histplot(frame["priority_score"],bins=30,color=COLORS["retained"],ax=ax)
    save(fig,"priority_distribution")
    fig,ax=plot("budget","Illustrative budget and contact use","Fraction consumed")
    scenario=report["scenario"]
    ax.barh(["Budget","Contact capacity"],[scenario["budget_utilization"] or 0,scenario["capacity_utilization"] or 0],
            color=[COLORS["retained"],COLORS["churn"]])
    ax.set_xlim(0,1)
    save(fig,"budget_utilization")
    fig,ax=plot("sensitivity","Scenario net benefit · assumed inputs","Effectiveness assumption","Cost per contact · source units")
    values=pd.DataFrame(report["sensitivity"]).pivot(index="cost",columns="effectiveness",values="net_benefit")
    sns.heatmap(values,annot=True,fmt=".0f",cmap="vlag",center=0,ax=ax)
    save(fig,"scenario_sensitivity")
