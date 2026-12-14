import "server-only";
import { platformClient } from "@/lib/api/platform";
import { contracts, defaultPlan, scenarioLimits, type Preview, type View } from "@/lib/preview";

export class InvalidPreview extends Error {}

function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== "object" || Array.isArray(value)) throw new InvalidPreview();
  return value as Record<string, unknown>;
}
function number(value: unknown) {
  if (typeof value !== "number" || !Number.isFinite(value)) throw new InvalidPreview();
  return value;
}
function optionalNumber(value: unknown) {
  return value == null ? null : number(value);
}
function string(value: unknown) {
  if (typeof value !== "string") throw new InvalidPreview();
  return value;
}
function bounded(
  query: URLSearchParams,
  name: string,
  defaultValue: number,
  min: number,
  max: number,
) {
  const input = query.get(name);
  if (input === null) return defaultValue;
  if (!/^\d{1,5}$/.test(input)) throw new RangeError("Invalid demo parameters.");
  const value = Number(input);
  if (value < min || value > max) throw new RangeError("Invalid demo parameters.");
  return value;
}

export async function getPreview(
  kind: View,
  query: URLSearchParams,
  signal: AbortSignal,
): Promise<Preview | null> {
  const api = platformClient({ demo: true }, signal);
  switch (kind) {
    case "overview": {
      const data = await api.analytics("overview");
      if (!data.demo) throw new InvalidPreview();
      const metrics = object(data.metrics);
      const customers = number(metrics.customers);
      const risks = Object.entries(object(metrics.risk_distribution)).map(([label, count]) => ({
        label,
        count: number(count),
      }));
      return customers
        ? {
            kind,
            customers,
            risks,
            churn: optionalNumber(metrics.observed_churn_proportion),
            exposure: optionalNumber(metrics.exposure_proxy),
          }
        : null;
    }
    case "prediction":
    case "explain": {
      const contract = contracts.find((option) => option === query.get("contract")) ?? contracts[0];
      const record = await api.predict({
        features: {
          tenure_months: bounded(query, "tenure", 24, 1, 72),
          monthly_charges: bounded(query, "charge", 62, 18, 120),
          contract,
          internet_service: "DSL",
        },
        explain: kind === "explain",
      });
      const explanation = record.explanation;
      return {
        kind,
        model: string(record.model_version),
        probability: number(record.churn_probability),
        threshold: number(record.decision_threshold),
        risk: string(record.risk_category),
        warnings: record.warnings.map(string),
        explanation: explanation
          ? {
              scale: string(explanation.scale),
              baseline: number(explanation.baseline),
              output: number(explanation.raw_output),
              features: [...explanation.positive, ...explanation.negative]
                .map((value) => ({ label: string(value.feature), value: number(value.value) }))
                .sort((a, b) => Math.abs(b.value) - Math.abs(a.value))
                .slice(0, 8),
            }
          : null,
      };
    }
    case "segments": {
      const data = await api.map({ points: 180 });
      if (!data.demo) throw new InvalidPreview();
      const points = data.points.map((row) => {
        const value = object(row);
        return {
          id: string(value.customer_ref),
          segment: string(value.segment_id),
          x: number(value.pc1),
          y: number(value.pc2),
        };
      });
      const groups = data.segments.map((row) => {
        const value = object(row);
        return {
          id: string(value.segment_id),
          name: string(value.segment_name),
          size: number(value.customers),
        };
      });
      return points.length
        ? {
            kind,
            total: number(data.total),
            version: string(data.segmentation_version),
            variance: data.explained_variance_ratio.map(number),
            points,
            groups,
          }
        : null;
    }
    case "profile": {
      const selection = query.get("customer");
      if (selection !== null && !/^[0-9a-f]{24}$/.test(selection))
        throw new RangeError("Invalid demo customer.");
      const page = selection ? null : await api.customers({ limit: 1 });
      if (page && !page.demo) throw new InvalidPreview();
      const reference = selection ?? page?.items[0]?.customer_ref;
      if (!reference) return null;
      const profile = await api.customer360(reference);
      if (!profile.demo) throw new InvalidPreview();
      const customer = profile.customer;
      const guidance = profile.recommendation;
      return {
        kind,
        id: string(customer.customer_ref),
        tenure: optionalNumber(customer.features.tenure_months),
        charge: optionalNumber(customer.features.monthly_charges),
        contract: customer.features.contract ?? null,
        risk: customer.risk_category ?? null,
        probability: optionalNumber(customer.propensity),
        segment: customer.segment_id ?? null,
        tier: customer.value_tier ?? null,
        recommendation: guidance && typeof guidance.action === "string" ? guidance.action : null,
      };
    }
    case "exposure": {
      const data = await api.revenue("exposure-by-segment");
      if (!data.demo) throw new InvalidPreview();
      const metrics = object(data.metrics);
      return number(metrics.customers)
        ? {
            kind,
            exposure: optionalNumber(metrics.exposure_proxy),
            listed: optionalNumber(metrics.charges_total),
            groups: (data.groups ?? []).map((row) => ({
              label: string(row.group),
              exposure: number(row.exposure_proxy),
            })),
          }
        : null;
    }
    case "plan": {
      const budget = bounded(query, "budget", defaultPlan.budget, ...scenarioLimits.budget);
      const cost = bounded(query, "cost", defaultPlan.cost, ...scenarioLimits.cost);
      const capacity = bounded(query, "capacity", defaultPlan.capacity, ...scenarioLimits.capacity);
      const effect = bounded(query, "effect", defaultPlan.effect, ...scenarioLimits.effect);
      const data = await api.optimizeRetention({
        budget,
        cost,
        capacity,
        effectiveness: effect / 100,
      });
      if (!data.demo) throw new InvalidPreview();
      const metrics = object(data.metrics);
      return {
        kind,
        selected: number(metrics.selected),
        spent: number(metrics.spent),
        net: number(metrics.net_benefit),
        benefit: number(metrics.retained_value),
        eligible: number(metrics.eligible),
        budget,
        cost,
        capacity,
        effect,
      };
    }
  }
}
