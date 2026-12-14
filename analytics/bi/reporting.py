"""Render an audit-friendly Markdown report using computed results."""


def markdown(report):
    e, c, s = report["executive"], report["clustering"], report["scenario"]
    out = [
        "# RetainIQ benchmark business intelligence", "",
        f"Frozen model `{report['model_version']}` · segmentation `{report['segmentation_version']}`.", "",
        f"The verified benchmark contains {e['customers']:,} records. Observed churn proportion is "
        f"{e['observed_churn_proportion']:.2%}. Listed monthly charges total {e['charges_total']:,.2f} "
        f"source units. The propensity-weighted exposure proxy is **{e['exposure_proxy']:,.2f}** source units.",
        "The source has unknown currency, time horizon and representativeness. Descriptive scoring covers the full "
        "benchmark, including model-development rows. This report cannot establish monthly losses, MRR, treatment effect or CLV.",
        "", "## Segment profiles", "",
        "| Segment | Customers | Median tenure | Mean monthly charges | Observed churn | Mean propensity | Exposure proxy |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    out.extend(f"| {r['segment_id']} {r['segment_name']} | {r['customers']:,} | {r['median_tenure']:.0f} | "
               f"{r['charges_mean']:.2f} | {r['observed_churn_proportion']:.2%} | "
               f"{r['propensity_mean']:.2%} | {r['exposure_proxy']:,.2f} |" for r in report["profiles"])
    out += ["", f"Selection: {c['selection']}", "",
            f"Selected silhouette {c['selected']['silhouette']:.4f}, mean resample ARI {c['selected']['resample_ari']:.4f}. "
            f"First three PC variance shares are {', '.join(f'{x:.2%}' for x in c['pca_ratio'][:3])} "
            f"({sum(c['pca_ratio'][:3]):.2%} total). Segment names describe charge levels and modal internet categories.",
            "", "## Clustering comparisons", "", "| Method and settings | Clusters | Silhouette | DB | CH | Noise | Min share |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in c["comparison"]:
        parameters=row.get("linkage","")
        if row["family"]=="dbscan":
            parameters=f"ε {row['epsilon']:.3f}, min {row['min_samples']}"
        sil="—" if row["silhouette"] is None else f"{row['silhouette']:.4f}"
        db="—" if row["davies_bouldin"] is None else f"{row['davies_bouldin']:.3f}"
        ch="—" if row["calinski_harabasz"] is None else f"{row['calinski_harabasz']:.1f}"
        out.append(f"| {row['family']} {parameters} | {row['clusters']} | {sil} | {db} | {ch} | "
                   f"{row['noise_share']:.2%} | {row['min_share']:.2%} |")
    out += ["", "## Value and exposure", "",
            f"Value cuts are {', '.join(f'{x:.2f}' for x in report['thresholds']['value_boundaries'])} source units. "
            f"The top fifth contributes {report['concentration']['top_fifth_charge_share']:.2%} of listed charges "
            f"and {report['concentration']['top_fifth_exposure_share']:.2%} of exposure.",
            f"Observed cumulative listed charges sum to {e['cumulative_charges_total']:,.2f} source units across "
            f"{e['cumulative_charges_count']:,} records with known amounts.",
            "", "| Risk–value quadrant | Customers | Charges | Exposure proxy |", "| --- | ---: | ---: | ---: |"]
    out.extend(f"| {r['quadrant']} | {r['customers']:,} | {r['charges_total']:,.2f} | {r['exposure_proxy']:,.2f} |"
               for r in report["risk_value_matrix"])
    out += ["", "## Scenario planning", "",
            f"Under the explicitly assumed inputs in the JSON report, {s['eligible']:,} customers qualified and "
            f"{s['selected']:,} were selected. Spend {s['spent']:,.2f}, modeled retained value "
            f"{s['retained_value']:,.2f}, and net benefit {s['net_benefit']:,.2f} are illustrative source-unit outputs.",
            f"SQL reconciliation: **{report['sql']['status']}**.", "",
            "The JSON includes performance timings, assumptions, sensitivity, scoped maps, and distribution details. "
            "The map sample includes pseudonymous references. Restrict customer-level analysis to authorized users.", ""]
    return "\n".join(out)
