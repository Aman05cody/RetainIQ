export const views = [
  "overview",
  "prediction",
  "explain",
  "segments",
  "profile",
  "exposure",
  "plan",
] as const;
export type View = (typeof views)[number];

export type Preview =
  | {
      kind: "overview";
      customers: number;
      churn: number | null;
      exposure: number | null;
      risks: { label: string; count: number }[];
    }
  | {
      kind: "prediction" | "explain";
      model: string;
      probability: number;
      risk: string;
      threshold: number;
      warnings: string[];
      explanation: {
        scale: string;
        baseline: number;
        output: number;
        features: { label: string; value: number }[];
      } | null;
    }
  | {
      kind: "segments";
      total: number;
      version: string;
      variance: number[];
      points: { id: string; segment: string; x: number; y: number }[];
      groups: { id: string; name: string; size: number }[];
    }
  | {
      kind: "profile";
      id: string;
      tenure: number | null;
      charge: number | null;
      contract: string | null;
      risk: string | null;
      probability: number | null;
      segment: string | null;
      tier: string | null;
      recommendation: string | null;
    }
  | {
      kind: "exposure";
      exposure: number | null;
      listed: number | null;
      groups: { label: string; exposure: number }[];
    }
  | {
      kind: "plan";
      selected: number;
      spent: number;
      net: number;
      benefit: number;
      eligible: number;
      budget: number;
      cost: number;
      capacity: number;
      effect: number;
    };

export const defaultPlan = { budget: 500, cost: 12, capacity: 40, effect: 15 };
export const scenarioLimits = {
  budget: [0, 3000],
  cost: [1, 120],
  capacity: [1, 200],
  effect: [0, 50],
} as const;
export const contracts = ["Month-to-month", "One year", "Two year"] as const;
