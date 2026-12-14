import "server-only";

import type { Workspace } from "./scope";
import type { CopilotAnswer, Evidence, EvidenceRow, Intent } from "./copilot-contract";

const record = (value: unknown): Record<string, unknown> =>
  value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
const finite = (value: unknown): value is number =>
  typeof value === "number" && Number.isFinite(value);
const text = (value: unknown): string =>
  typeof value === "string" ? value.slice(0, 100) : "Unknown";
const feature = (value: unknown): string => text(value).replaceAll("_", " ");
type Unit = EvidenceRow["unit"];

function row(label: string, value: unknown, unit: Unit, href?: string): EvidenceRow[] {
  return finite(value) ? [{ label, value, unit, href }] : [];
}

function evidence(label: string, definition: string, rows: EvidenceRow[], chart = false): Evidence {
  return { label, definition, rows: rows.slice(0, 8), chart };
}

export async function readEvidence(context: Workspace, intent: Intent): Promise<CopilotAnswer> {
  const { api, base, demo } = context;
  const result: CopilotAnswer = {
    tool: intent.tool,
    scope: demo ? "IBM Telco benchmark · Demo" : "Authorized organization · Current workspace",
    dataset: null,
    model: null,
    source: base,
    sourceLabel: "Executive Overview",
    filters: "Current dataset snapshot",
    summary: "",
    evidence: [],
  };
  const provenance = (data: { import_id?: string | null; model_version?: string | null }) => {
    result.dataset = data.import_id ?? null;
    result.model = data.model_version ?? null;
  };
  const source = (path: string, label: string) => {
    result.source = base + path;
    result.sourceLabel = label;
  };

  switch (intent.tool) {
    case "overview":
    case "limitations": {
      const data = await api.analytics("overview");
      provenance(data);
      const m = data.metrics;
      result.summary =
        intent.tool === "overview"
          ? "The snapshot describes the recorded customer cohort. Observed churn proportions use customers with a known label."
          : "The available data describes a snapshot. Event history, future churn horizon and a verified currency are unavailable on this analytical surface. Check label and charge coverage before interpreting comparisons.";
      result.evidence = [
        evidence(
          "Snapshot coverage",
          "Customer counts and availability of source labels and charges.",
          [
            ...row("Customers", m.customers, "count"),
            ...row("Known churn labels", m.label_count, "count"),
            ...row("Known listed charges", m.charges_count, "count"),
          ],
        ),
        evidence(
          "Observed churn",
          "Observed churned divided by customers with a known churn label.",
          [...row("Observed churn proportion", m.observed_churn_proportion, "share")],
        ),
      ];
      break;
    }
    case "contracts":
    case "segments": {
      const segments = intent.tool === "segments";
      const data = segments ? await api.segments() : await api.analytics("contracts");
      provenance(data);
      source(
        segments ? "/segments" : "/revenue",
        segments ? "Customer Segments" : "Revenue Intelligence",
      );
      const groups = (data.groups ?? [])
        .filter((group) => !intent.segment || group.group === intent.segment)
        .sort(
          (a, b) =>
            (finite(b.observed_churn_proportion) ? b.observed_churn_proportion : -1) -
            (finite(a.observed_churn_proportion) ? a.observed_churn_proportion : -1),
        );
      if (intent.segment) result.filters = `Segment ${intent.segment}`;
      result.summary =
        groups.length && finite(groups[0].observed_churn_proportion)
          ? `${text(groups[0].group)} has the highest observed churn proportion among the groups included below. The comparison is descriptive.`
          : "A comparison cannot be determined for the requested groups.";
      result.evidence = [
        evidence(
          "Observed churn proportion",
          "Observed churned divided by the number of customers with known labels in each group.",
          groups.flatMap((group) =>
            row(text(group.group), group.observed_churn_proportion, "share"),
          ),
          true,
        ),
        evidence(
          "Known labels by group",
          "Group denominators used for observed churn.",
          groups.flatMap((group) => row(text(group.group), group.label_count, "count")),
        ),
      ];
      break;
    }
    case "risk":
    case "exposure": {
      const exposure = intent.tool === "exposure";
      const data = exposure
        ? await api.revenue("exposure-by-risk")
        : await api.analytics("risk-distribution");
      provenance(data);
      if (exposure) source("/revenue", "Revenue Intelligence");
      const groups = (data.groups ?? []).filter(
        (group) => !exposure || ["high", "critical"].includes(String(group.group)),
      );
      if (exposure) result.filters = "Risk categories high and critical";
      result.summary = exposure
        ? "Exposure combines listed monthly charges and calibrated propensity in source units. It carries no verified forecasting horizon."
        : "These risk categories are model score bands for the current snapshot.";
      const measured = groups.filter(
        (group) =>
          finite(group.exposure_proxy) && finite(group.exposure_count) && group.exposure_count > 0,
      );
      result.evidence = [
        ...(exposure && measured.length
          ? [
              evidence(
                "Combined exposure proxy",
                "Sum across modeled high and critical groups with available inputs.",
                row(
                  "High and critical",
                  measured.reduce((sum, group) => sum + Number(group.exposure_proxy), 0),
                  "source units",
                ),
              ),
            ]
          : []),
        evidence(
          exposure ? "Exposure by risk category" : "Risk distribution",
          exposure
            ? "Sum of monthly charges multiplied by individual propensity."
            : "Count of customers in each score band.",
          (exposure ? measured : groups).flatMap((group) =>
            row(
              text(group.group),
              exposure ? group.exposure_proxy : group.customers,
              exposure ? "source units" : "count",
            ),
          ),
          true,
        ),
      ];
      break;
    }
    case "priority": {
      const data = await api.retention({ mode: "protect", limit: 8 });
      provenance(data);
      source("/retention", "Retention Studio");
      result.filters = "High and premium value tiers · protect ranking";
      result.summary =
        "The protect ranking surfaces high-value customers for human review. Treatment effectiveness is unknown.";
      result.evidence = [
        evidence(
          "Ranked customers",
          "Calibrated propensity for the first high or premium customers in the protect ranking.",
          (data.groups ?? [])
            .filter((group) => ["high", "premium"].includes(String(group.value_tier)))
            .flatMap((group) => {
              const id = text(group.customer_ref);
              return row(
                id,
                group.propensity,
                "share",
                base + "/customers/" + encodeURIComponent(id),
              );
            })
            .slice(0, 5),
        ),
      ];
      break;
    }
    case "model":
    case "features": {
      source("/models", "Model Intelligence");
      const model = await api.model();
      result.model = model.version;
      result.dataset = model.data_sha256;
      result.filters = "Frozen training dataset fingerprint";
      if (intent.tool === "features") {
        const shap = await api.globalExplanation();
        result.summary =
          "Feature importance shows average absolute contributions to the raw output on the frozen explanation sample. These contributions describe model behavior.";
        const rows = Object.entries(record(shap.importance))
          .filter((entry): entry is [string, number] => finite(entry[1]))
          .sort((a, b) => b[1] - a[1])
          .slice(0, 6)
          .flatMap(([key, value]) => row(feature(key), value, "log-odds"));
        result.evidence = [
          evidence("Global SHAP", "Mean absolute grouped SHAP values in raw log-odds.", rows, true),
        ];
      } else {
        const metrics = await api.evaluation(model.version);
        const held = record(metrics.held_out);
        result.summary =
          "The held-out scores measure performance on the frozen benchmark. Calibration and accuracy can change when the model is applied to a different population.";
        result.evidence = [
          evidence(
            "Probability reliability",
            "Brier score is the mean squared probability error. Expected calibration error summarizes differences between predicted and observed proportions.",
            [
              ...row("Brier score", held.brier, "score"),
              ...row("Calibration error (10 bins)", held.ece10, "share"),
            ],
          ),
          evidence(
            "Discrimination",
            "ROC AUC ranks positives against negatives. Average precision summarizes precision across recall levels.",
            [
              ...row("ROC AUC", held.roc_auc, "score"),
              ...row("Average precision", held.ap, "score"),
            ],
          ),
        ];
      }
      break;
    }
    case "customer": {
      if (!intent.customer) break;
      const profile = await api.customer360(intent.customer, true);
      provenance({ import_id: profile.customer.import_id, model_version: profile.model_version });
      source(`/customers/${encodeURIComponent(intent.customer)}?explain=true`, "Customer 360");
      result.filters = "One verified customer reference";
      result.summary =
        "The local SHAP contributions explain how the current feature record moves the model output around its baseline. The contributions do not measure treatment effects.";
      const explanation = profile.explanation;
      const score = profile.customer.propensity ?? profile.latest_prediction?.churn_probability;
      result.evidence = [
        evidence(
          "Calibrated propensity",
          "Current available model score. A future forecasting horizon has not been validated.",
          row("Customer propensity", score, "share"),
        ),
        evidence(
          "Largest local SHAP contributions",
          "Signed changes in raw model log-odds relative to the explanation baseline.",
          [
            ...(explanation?.positive.slice(0, 3) ?? []),
            ...(explanation?.negative.slice(0, 3) ?? []),
          ].flatMap((item) => row(feature(item.feature), item.value, "log-odds")),
        ),
      ];
      break;
    }
    case "scenario": {
      if (!intent.plan) break;
      const data = await api.optimizeRetention(intent.plan);
      provenance(data);
      source("/retention", "Retention Studio");
      const { budget, capacity, cost, effectiveness } = intent.plan;
      result.filters = `Budget ${budget} · capacity ${capacity} · cost ${cost} · assumed effectiveness ${effectiveness * 100}% · studio defaults for other assumptions`;
      result.summary =
        "The budget calculation uses assumed effectiveness and the current eligible cohort. The resulting values are illustrative scenario outputs.";
      result.evidence = [
        evidence("Modeled value and cost", "Scenario benefit and spend in source units.", [
          ...row("Modeled retained value", data.metrics.retained_value, "source units"),
          ...row("Net modeled benefit", data.metrics.net_benefit, "source units"),
          ...row("Contact spend", data.metrics.spent, "source units"),
        ]),
        evidence(
          "Capacity and eligibility",
          "Eligible cohort size and selected contacts after cost and capacity constraints.",
          [
            ...row("Selected contacts", data.metrics.selected, "count"),
            ...row("Eligible customers", data.metrics.eligible, "count"),
            ...row("Capacity utilization", data.metrics.capacity_utilization, "share"),
          ],
        ),
      ];
    }
  }
  result.evidence = result.evidence.filter((item) => item.rows.length);
  if (!result.evidence.length)
    result.summary = "The authorized dataset has no available evidence for this question.";
  return result;
}
