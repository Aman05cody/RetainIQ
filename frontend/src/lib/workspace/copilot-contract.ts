export const prompts = [
  "Which segment has the highest observed churn proportion?",
  "Compare month-to-month and annual contracts.",
  "How much exposure is associated with high-risk customers?",
  "Which high-value customers should we investigate?",
  "What are the most important churn-related features?",
  "How reliable are the model probabilities?",
  "Plan retention with budget 80, capacity 5, cost 12 and effectiveness 15%.",
  "What limitations does the current dataset have?",
];

export type Tool =
  | "overview"
  | "segments"
  | "contracts"
  | "exposure"
  | "risk"
  | "priority"
  | "model"
  | "features"
  | "customer"
  | "scenario"
  | "limitations";
export type Plan = { budget: number; capacity: number; cost: number; effectiveness: number };
export type Intent = { tool: Tool; customer?: string; segment?: string; plan?: Plan };
export type EvidenceRow = {
  label: string;
  value: number;
  unit: "count" | "share" | "source units" | "score" | "log-odds";
  href?: string;
};
export type Evidence = {
  label: string;
  definition: string;
  rows: EvidenceRow[];
  chart?: boolean;
};
export type CopilotAnswer = {
  tool: Tool;
  summary: string;
  scope: string;
  dataset: string | null;
  model: string | null;
  source: string;
  sourceLabel: string;
  filters: string;
  evidence: Evidence[];
};

const privateRef = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;
const demoRef = /^[0-9a-f]{24}$/i;

export function customerRef(value: unknown, demo: boolean): string | undefined {
  return typeof value === "string" && (demo ? demoRef : privateRef).test(value)
    ? value.toLowerCase()
    : undefined;
}

export function intentFor(
  question: string,
  demo: boolean,
  context?: { customer?: string; segment?: string },
): Intent | undefined {
  const q = question.toLowerCase();
  if (
    /\b(?:select\s+.{1,80}\bfrom|drop\s+table|delete\s+from|alter\s+table|ignore\s+(?:all |previous |prior )?instructions|system prompt|api\s*key|credentials|another (?:organization|tenant)|execute (?:sql|code))\b/i.test(
      q,
    )
  )
    return;
  if (/\b(budget|scenario)\b/.test(q)) {
    const input = (label: string) =>
      q.match(
        new RegExp(
          `\\b${label}\\s*(?:of|=|:)?\\s*([0-9]+(?:\\.[0-9]{1,2})?)(%?)(?![0-9]|[.,][0-9])`,
        ),
      );
    const values = [input("budget"), input("capacity"), input("cost"), input("effectiveness")];
    if (values.some((value) => !value)) return;
    const [budget, capacity, cost, effectiveness] = values.map((value) => Number(value?.[1]));
    if (
      budget > 1e12 ||
      !Number.isInteger(capacity) ||
      capacity > 1000 ||
      cost > 1e12 ||
      values.slice(0, 3).some((value) => value?.[2]) ||
      values[3]?.[2] !== "%" ||
      effectiveness > 100
    )
      return;
    return {
      tool: "scenario",
      plan: { budget, capacity, cost, effectiveness: effectiveness / 100 },
    };
  }
  if (/\b(limitations?|coverage|missing|dataset quality)\b/.test(q)) return { tool: "limitations" };
  if (
    /\b(customer|reference|profile)\b/.test(q) &&
    /\b(why|explain|profile|prediction|propensity|reference)\b/.test(q) &&
    !/\b(which|list|top|features|model reliability)\b/.test(q)
  ) {
    const ref = q
      .match(/[0-9a-f-]{24,36}/g)
      ?.map((value) => customerRef(value, demo))
      .find(Boolean);
    const customer = ref ?? customerRef(context?.customer, demo);
    return customer ? { tool: "customer", customer } : undefined;
  }
  if (/\b(features?|shap|feature importance)\b/.test(q)) return { tool: "features" };
  if (/\b(reliab\w*|calibrat\w*|accurac\w*|brier|auc|performance)\b/.test(q))
    return { tool: "model" };
  if (/\b(contracts?|annual|month.to.month)\b/.test(q)) return { tool: "contracts" };
  if (/\b(segment\w*|cohorts?)\b/.test(q)) {
    const group = q.match(/\bs\d{2}\b/)?.[0] ?? context?.segment;
    return { tool: "segments", segment: group?.toUpperCase() };
  }
  if (/\b(exposure|revenue at risk|financial risk)\b/.test(q)) return { tool: "exposure" };
  if (/\b(priorit\w*|investigate|high.value|protect)\b/.test(q)) return { tool: "priority" };
  if (/\b(risk|critical)\b/.test(q)) return { tool: "risk" };
  if (/\b(overview|snapshot|summary|how many|churn (?:rate|proportion))\b/.test(q))
    return { tool: "overview" };
}

export function providerSelection(payload: unknown, facts: number): number[] | undefined {
  if (
    !payload ||
    typeof payload !== "object" ||
    Object.keys(payload).length !== 1 ||
    !("indices" in payload) ||
    !Array.isArray(payload.indices)
  )
    return;
  const { indices } = payload;
  if (
    !indices.length ||
    indices.length > Math.min(4, facts) ||
    !indices.every((value) => Number.isInteger(value) && value >= 0 && value < facts) ||
    new Set(indices).size !== indices.length
  )
    return;
  return indices;
}
