"""RetainIQ figure styles and aggregate chart exports."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import pandas as pd
import plotly.express as px
import seaborn as sns

from retainiq.analysis.dataset import NUMERIC, TARGET, prepare_context
from retainiq.analysis.explore import group_rates

COLORS = {"ink": "#17312e", "churn": "#a63d2e", "retained": "#087e76", "paper": "#faf9f5"}


def axes(columns=1):
    sns.set_theme(style="whitegrid", rc={"figure.facecolor": COLORS["paper"], "axes.facecolor": COLORS["paper"],
                                       "text.color": COLORS["ink"], "axes.labelcolor": COLORS["ink"]})
    figure, ax = plt.subplots(1, columns, figsize=(6.7 if columns == 1 else 11.5, 4.5), layout="constrained")
    return figure, ax


def outcome_figure(data):
    fig, ax = axes()
    counts = data[TARGET].value_counts()
    bars = ax.bar(["Retained proxy", "Observed churn"], [counts.get(False, 0), counts.get(True, 0)],
                  color=[COLORS["retained"], COLORS["churn"]])
    ax.bar_label(bars, padding=3, fmt="{:,.0f}")
    ax.set(title="Observed churn labels", ylabel="Benchmark customers")
    ax.margins(y=.14)
    return fig


def quality_figure(data):
    fig, (left, right) = axes(2)
    numeric = data[NUMERIC]
    left.barh(numeric.columns, numeric.isna().sum(), color=COLORS["ink"])
    left.set(title="Missing numeric values", xlabel="Customer records")
    sns.boxplot(x=data["total_charges"], ax=right, color=COLORS["retained"])
    right.set(title="Recorded cumulative-charge distribution", xlabel="Source charge units")
    return fig


def distribution_figure(data):
    fig, (left, right) = axes(2)
    sns.histplot(data=data, x="monthly_charges", kde=True, bins=26, ax=left, color=COLORS["retained"])
    left.set(title="Monthly charge distribution", xlabel="Source charge units")
    chart = data.assign(outcome=data[TARGET].map({True: "Observed churn", False: "Retained proxy"}))
    sns.violinplot(data=chart, x="outcome", y="tenure_months", inner="quart", cut=0, ax=right,
                   color=COLORS["retained"])
    right.set(title="Tenure by observed outcome", xlabel="", ylabel="Tenure in months")
    return fig


def behaviour_figure(data):
    fig, ax = axes()
    scoped = prepare_context(data)
    grouped = group_rates(scoped, ["contract", "tenure_band"])
    table = grouped.pivot(index="contract", columns="tenure_band", values="proportion").astype(float)
    counts = grouped.pivot(index="contract", columns="tenure_band", values="labeled")
    labels = [[f"{rate:.1%}\nn={int(count):,}" if pd.notna(rate) else ""
               for rate, count in zip(rates, sizes)]
              for rates, sizes in zip(table.to_numpy(), counts.to_numpy())]
    sns.heatmap(table, annot=labels, fmt="", vmin=0, vmax=1, cmap="YlOrBr", ax=ax,
                cbar_kws={"label": "Observed churn proportion", "format": PercentFormatter(1)})
    ax.set(title="Observed churn by contract and tenure", xlabel="Tenure in months", ylabel="Contract")
    ax.tick_params(axis="y", labelrotation=0)
    return fig


def correlation_figure(data):
    fig, ax = axes()
    sns.heatmap(data[NUMERIC].corr(method="spearman"), annot=True, fmt=".2f", vmin=-1, vmax=1,
                center=0, cmap="vlag", ax=ax)
    ax.set(title="Spearman association among numeric fields")
    return fig


def support_figure(result):
    fig, ax = axes()
    contrast = result["support"]["rate_contrast"]
    labels = [f"Support · n={contrast['yes_n']:,}", f"No support · n={contrast['no_n']:,}"]
    positions = [contrast["yes_rate"], contrast["no_rate"]]
    bars = ax.barh(labels, positions, color=[COLORS["retained"], COLORS["churn"]])
    ax.bar_label(bars, labels=[f"{value:.1%}" for value in positions], padding=5)
    ax.set(title="Support adoption and observed churn", xlim=(0, 1),
           xlabel="Observed churn proportion among internet subscribers")
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    return fig


def pareto_figure(data):
    fig, ax = axes()
    ranked = data["monthly_charges"].dropna().sort_values(ascending=False).reset_index(drop=True)
    share = (ranked.cumsum() / ranked.sum()).to_numpy(dtype=float)
    customers = (ranked.index + 1) / len(ranked)
    ax.plot(customers, share, color=COLORS["retained"], label="Recorded monthly charges", linewidth=2.5)
    ax.plot([0, 1], [0, 1], "--", color="#666666", label="Equal charge share", linewidth=1)
    ax.axvline(.20, color=COLORS["churn"], alpha=.8, linestyle=":", label="Top 20% of customers")
    ax.legend(loc="lower right")
    ax.set(title="Concentration of recorded monthly charges", xlabel="Customer share, highest charges first",
           ylabel="Cumulative share of charges", xlim=(0, 1), ylim=(0, 1))
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    return fig


def training_figure(features):
    fig, ax = axes()
    counts = features["service_count"].value_counts().sort_index()
    ax.bar(counts.index.astype(str), counts, color=COLORS["retained"])
    ax.set(title="Candidate service-count feature · training partition", xlabel="Adopted services",
           ylabel="Training customers")
    return fig


def interactive_contracts(data):
    groups = group_rates(prepare_context(data), ["contract", "tenure_band"])
    return px.bar(groups, x="contract", y="proportion", facet_col="tenure_band", color="contract",
                  color_discrete_sequence=[COLORS["ink"], COLORS["retained"], COLORS["churn"]],
                  hover_data={"customers": True, "churned": True, "proportion": ":.1%"},
                  title="Observed churn across contract and tenure groups",
                  labels={"proportion": "Observed churn proportion", "contract": "Contract",
                          "tenure_band": "Tenure in months"}, template="plotly_white"
                  ).update_yaxes(range=[0, 1], tickformat=".0%").update_layout(xaxis_title=None)


def export_figures(data, stats_results, features, folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    for name, chart, values in (
        ("observed_outcomes", outcome_figure, data),
        ("data_quality", quality_figure, data),
        ("distributions", distribution_figure, data),
        ("contract_tenure", behaviour_figure, data),
        ("numeric_associations", correlation_figure, data),
        ("support_association", support_figure, stats_results),
        ("charge_concentration", pareto_figure, data),
        ("training_service_count", training_figure, features),
    ):
        figure = chart(values)
        figure.savefig(folder / f"{name}.png", dpi=180)
        plt.close(figure)
    interactive_contracts(data).write_html(folder / "contract_tenure.html", div_id="retainiq-contract-tenure")
