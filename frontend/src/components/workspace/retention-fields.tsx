import type { RetentionDefaults } from "@/lib/api/platform";

const fields = [
  ["budget", "Budget (source units)", 0, 1e12, 0.01],
  ["capacity", "Contact capacity", 0, 1000, 1],
  ["cost", "Per-contact cost", 0, 1e12, 0.01],
  ["effect", "Assumed effectiveness (%)", 0, 100, 1],
  ["months", "Assumed horizon (months)", 1, 120, 1],
  ["min_risk", "Min. propensity (%)", 0, 100, 1],
] as const;

export const benchmarkDefaults: RetentionDefaults = {
  budget: 500,
  capacity: 40,
  cost: 12,
  effect: 15,
  months: 6,
  min_risk: 30,
};

export function RetentionFields({ defaults }: { defaults: RetentionDefaults }) {
  return fields.map(([key, label, min, max, step]) => (
    <label key={key}>
      {label}
      <input
        name={key}
        type="number"
        required
        defaultValue={defaults[key]}
        min={min}
        max={max}
        step={step}
      />
    </label>
  ));
}
