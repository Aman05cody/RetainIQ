"""Rebuild descriptive reports, split artifacts and publication figures."""

import argparse
import json
import os
from pathlib import Path

import matplotlib

from retainiq.analysis import explore, features, statistics
from retainiq.analysis.dataset import DATA_DIR, SEED, load_verified, split_customers, training_rows
from retainiq.analysis.reconcile import reconcile
from retainiq.core.config import Settings
from retainiq.data.pipeline import sha256, write_json

QUESTIONS = {
    "contract": ("Does contract type have different observed churn proportions?", "The outcome and contract are independent.",
                 "At least one contract proportion differs.", "Independent customers and adequate expected counts."),
    "tenure": ("Do tenure distributions differ by outcome?", "The two tenure distributions are identical.",
               "The distributions differ.", "Independent observations and tie-adjusted ranks; a median interpretation needs similar shapes."),
    "charges": ("Does mean monthly charge differ by outcome?", "The two population means are equal.",
                "The means differ.", "Independent observations, finite variance, large groups; Welch allows unequal variances."),
    "support": ("Is technical support associated with churn among internet subscribers?", "Support and outcome are independent.",
                "The proportions differ.", "Independent observations and adequate counts; excludes customers without internet."),
    "payment": ("Do payment categories differ in observed churn?", "Payment method and outcome are independent.",
                "At least one payment proportion differs.", "Independent customers and adequate expected counts."),
}

RATIONALE = {
    "contract": "Categorical contract and binary outcome call for a contingency-table test.",
    "tenure": "Bounded, tied tenure values make a rank-based contrast useful.",
    "charges": "The business estimand is a difference in average charges, with unequal variance allowed.",
    "support": "Both variables are binary within the eligible internet customer population.",
    "payment": "The categorical payment method has multiple levels and the outcome is binary.",
}

BUSINESS = {
    "contract": "Review contract and tenure jointly before advancing an offer hypothesis.",
    "tenure": "Review onboarding and later lifecycle experiences separately.",
    "charges": "Investigate bundle mix and price changes with dated billing data.",
    "support": "Investigate access to support and differences in plan mix before designing a trial.",
    "payment": "Check billing failures and tenure by payment method using dated events.",
}


def insights(result):
    f = result["descriptive"]["finance"]
    contract = result["descriptive"]["groups"]["contract"]
    high = max(contract, key=lambda row: row["proportion"])
    low = min(contract, key=lambda row: row["proportion"])
    test = result["hypotheses"]
    support = test["support"]["rate_contrast"]
    return [
        {"title": "Observed churn across contract groups", "group": high["contract"], "metric": high["proportion"],
         "comparison": {"group": low["contract"], "proportion": low["proportion"]},
         "evidence": test["contract"], "interpretation": "The distribution of labels varies by contract.",
         "action": "Examine onboarding and contract choices jointly before defining an intervention.",
         "limitations": "Cross-sectional groups differ in tenure and other attributes. The omnibus result does not test this specific pair.",
         "source": "descriptive.groups.contract and hypotheses.contract"},
        {"title": "Technical support adoption and observed churn", "group": "Internet subscribers with support",
         "metric": support["yes_rate"], "comparison": {"group": "Internet subscribers without support", "proportion": support["no_rate"]},
         "evidence": test["support"], "interpretation": "The rates describe observed support adoption and outcome.",
         "action": "Investigate eligibility, plan mix and support access before considering a controlled trial.",
         "limitations": "Adoption may reflect access or self-selection. The marginal comparison is exploratory.",
         "source": "hypotheses.support"},
        {"title": "Recorded charges are concentrated among higher-charge customers", "group": "Top 20% by recorded monthly charge",
         "metric": f["top_20pct_charge_share"], "comparison": {"equal_share_reference": f["top_20pct_customers"] / f["charge_rows"]},
         "evidence": {"included_customers": f["top_20pct_customers"]},
         "interpretation": "The share is based on a one-time distribution of listed charges.",
         "action": "Reconcile bundle composition and billing units before making an exposure claim.",
         "limitations": "Currency, payment receipt, MRR and future losses cannot be established from this sample.",
         "source": "descriptive.finance"},
    ]


def markdown(result):
    d, q, hypotheses = result["descriptive"], result["quality"], result["hypotheses"]
    f = d["finance"]
    outline = [
        "# RetainIQ IBM Telco benchmark analysis", "",
        "## Executive summary", "",
        f"The sample contains {d['customers']:,} customers and {d['columns']} publisher fields. "
        f"Observed churn is {d['observed_churn']:.2%} ({d['churned']:,} labels). "
        f"The sum of listed monthly charges is {f['total_charge_units']:,.2f} source units.",
        "", "## Dataset and quality", "",
        f"Source SHA-256 `{result['source']['sha256']}`. The cleaned data has {q['duplicate_keys']} duplicate keys "
        f"and {q['invalid_service_combinations']} inconsistent service combinations. "
        f"Total charges are missing for {q['missing']['total_charges']} customers, including "
        f"{q['missing_total_at_zero_tenure']} at zero tenure. See JSON for distributions and diagnostic flags.",
        "", "## Customer behaviour", "", "| Contract | Customers | Observed churn |", "| --- | ---: | ---: |",
    ]
    outline.extend(f"| {row['contract']} | {row['customers']:,} | {row['proportion']:.2%} |"
                   for row in d["groups"]["contract"])
    outline.extend(["", "| Profile with ≥100 customers | Customers | Observed churn |", "| --- | ---: | ---: |"])
    outline.extend(
        f"| {row['contract']}, {row['tenure_band']} months, {row['internet_service']} internet | "
        f"{row['customers']:,} | {row['proportion']:.2%} |" for row in d["profiles"][:5]
    )
    outline.extend(["", "## Hypothesis tests", "",
                    "Five two-sided exploratory hypotheses form one Holm-adjusted family at α = 0.05. Intervals are pointwise.",
                    "", "| Question | Method | Statistic | Raw p | Holm p | Effect |", "| --- | --- | ---: | ---: | ---: | --- |"])
    for key, row in hypotheses.items():
        outline.append(f"| {QUESTIONS[key][0]} | {row['method']} | {row['statistic']:.3f} | {row['p']:.3g} | "
                       f"{row['p_holm']:.3g} | {row['effect']:.4f} {row['effect_name']} |")
    for key, row in hypotheses.items():
        question, null, alternative, assumptions = QUESTIONS[key]
        decision = "Reject H₀" if row["reject"] else "Insufficient evidence to reject H₀"
        outline.extend(["", f"### {key.title()}", "",
                        f"{question} H₀ — {null} H₁ — {alternative}",
                        f"{RATIONALE[key]} {assumptions} {decision} at the family-adjusted threshold. "
                        f"{BUSINESS[key]} The benchmark cannot establish timing or causation.",
                        f"Complete-case n = {row['n']:,}."])
        if "min_expected" in row:
            outline.append(f"Smallest expected cell count = {row['min_expected']:.2f}.")
        if row.get("ci95") is not None:
            outline.append(f"Pointwise 95% interval for mean difference [{row['ci95'][0]:.2f}, {row['ci95'][1]:.2f}].")
        if key == "tenure":
            outline.append(f"Median tenure was {row['group_churn']:g} versus {row['group_retained']:g} months for churn and retained proxy.")
        if key == "support":
            c = row["rate_contrast"]
            outline.append(f"Support minus no support was {c['difference'] * 100:.2f} percentage points. "
                           f"The pointwise bootstrap 95% interval was [{c['ci95'][0] * 100:.2f}, {c['ci95'][1] * 100:.2f}] points.")
    outline.extend(["", "## Financial analysis", "",
                    f"Mean monthly charge was {f['mean_charge_units']:,.2f} and median {f['median_charge_units']:,.2f}. "
                    f"The highest-charge {f['top_20pct_customers']:,} customers account for {f['top_20pct_charge_share']:.2%} of the sum. "
                    f"Customers labeled churned account for {f['churn_associated_charge_units']:,.2f} charge units "
                    f"({f['churn_associated_charge_share']:.2%}).",
                    "", "| Contract | Charges | Average | Churn-associated charges |", "| --- | ---: | ---: | ---: |"])
    outline.extend(f"| {row['contract']} | {row['total_charge_units']:,.2f} | {row['mean_charge_units']:.2f} | "
                   f"{row['churn_associated_charge_units']:,.2f} |" for row in d["finance_groups"]["contract"])
    outline.extend(["", "## Feature engineering and Phase 4", "",
                    f"Predefined candidates were profiled on {result['split']['counts']['train']:,} training customers. "
                    "Keep the persisted test partition isolated and fit any learned transforms inside training folds.",
                    "", "## Business opportunities", ""])
    outline.extend(f"- **{item['title']}**. {item['action']}" for item in result["insights"])
    outline.extend(["", "## Limitations and reconciliation", "",
                    "This benchmark has unverified representativeness, absent record-level dates and no currency code. "
                    "Recorded charges cannot establish MRR, realized losses, CLV or forward exposure. The feature cutoff "
                    "and a forward churn horizon require authorized temporal data.",
                    "", f"PostgreSQL/Pandas reconciliation status — **{result['sql']['status']}**.", "",
                    "Full-benchmark descriptive evidence is for business reporting. Model development uses the training lane only.", ""])
    return "\n".join(outline)


def build(data_dir=DATA_DIR, import_id=None, dsn=None):
    data, source, phase2 = load_verified(data_dir)
    if bool(import_id) != bool(dsn):
        raise ValueError("Supply both a verified import ID and an authorized PostgreSQL DSN for SQL reconciliation.")
    membership = split_customers(data)
    training = training_rows(data, membership)
    analytical = {
        "source": source, "processed_sha256": phase2["processed_sha256"],
        "quality": explore.quality_profile(data), "descriptive": explore.describe(data),
        "hypotheses": statistics.tests(data),
        "training_features": features.training_feature_profile(training),
        "split": {"seed": SEED, "counts": {str(k): int(v) for k, v in membership["split"].value_counts().items()},
                  "strategy": "60/20/20 approximate, stratified by outcome after sorting unique customer key"},
        "sql": reconcile(dsn, import_id, source, phase2, data) if import_id else {"status": "unverified (no database requested)"},
    }
    for key, row in analytical["hypotheses"].items():
        question, null, alternative, assumptions = QUESTIONS[key]
        row.update(question=question, null=null, alternative=alternative, assumptions=assumptions,
                   rationale=RATIONALE[key], suggested_investigation=BUSINESS[key])
    analytical["insights"] = insights(analytical)
    reports = data_dir / "reports" / "eda"
    reports.mkdir(parents=True, exist_ok=True)
    split_dir = data_dir / "processed" / "eda"
    split_dir.mkdir(parents=True, exist_ok=True)
    split_file = split_dir / "splits.csv"
    membership.to_csv(split_file, index=False, lineterminator="\n")
    analytical["split"]["sha256"] = sha256(split_file)
    write_json(split_dir / "split_manifest.json", {
        **analytical["split"], "source_sha256": source["sha256"], "processed_sha256": phase2["processed_sha256"],
    })
    write_json(reports / "analysis.json", analytical)
    write_json(reports / "insights.json", {"scope": "full benchmark, business EDA", "insights": analytical["insights"]})
    (reports / "analysis.md").write_text(markdown(analytical), encoding="utf-8")
    matplotlib.use("Agg")
    from retainiq.analysis.visuals import export_figures
    export_figures(data, analytical["hypotheses"], features.engineer_features(training), data_dir / "reports" / "figures")
    return analytical


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--import-id", default=os.environ.get("RETAINIQ_ANALYSIS_IMPORT_ID"))
    arguments = parser.parse_args()
    secret = Settings().database_url if arguments.import_id else None
    if arguments.import_id and not secret:
        parser.error("SQL reconciliation requires an authorized DATABASE_URL.")
    result = build(arguments.data_dir, arguments.import_id, secret.get_secret_value() if secret else None)
    print(json.dumps({"report": str(arguments.data_dir / "reports" / "eda"), "sql": result["sql"],
                      "split": result["split"]}))


if __name__ == "__main__":
    main()
