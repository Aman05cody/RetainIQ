"use client";

import { useState } from "react";
import { ArrowUpRight } from "lucide-react";

import type { Preview } from "@/lib/preview";

export const fmt = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
export const integer = new Intl.NumberFormat("en-US");
export function percent(value: number | null) {
  return value === null ? "Unavailable" : `${fmt.format(value * 100)}%`;
}
export function numeric(value: number | null) {
  return value === null ? "Unavailable" : fmt.format(value);
}

function Metric({ label, value, caption }: { label: string; value: string; caption?: string }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
      {caption && <small>{caption}</small>}
    </div>
  );
}

function Bars({
  title,
  rows,
}: {
  title: string;
  rows: { label: string; value: number; display: string; color?: string }[];
}) {
  const max = Math.max(1e-9, ...rows.map((row) => Math.abs(row.value)));
  return (
    <div className="benchmark-chart">
      <h4>{title}</h4>
      <ul>
        {rows.map(({ label, value, display, color }) => (
          <li key={label}>
            <div>
              <span>{label.replaceAll("_", " ")}</span>
              <strong>{display}</strong>
            </div>
            <div className="bar-track" aria-hidden="true">
              <div
                className={color ? `bar-fill ${color}` : "bar-fill"}
                style={{ width: `${(Math.abs(value) / max) * 100}%` }}
              />
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

const riskOrder = ["low", "moderate", "high", "critical"];
const palette = ["#a89aff", "#68d5e8", "#f3a590", "#a0dcb7"];

export function PreviewVisual({
  result,
  selectCustomer,
}: {
  result: Preview;
  selectCustomer: (ref: string) => void;
}) {
  switch (result.kind) {
    case "overview":
      return (
        <>
          <div className="metric-grid">
            <Metric
              label="Benchmark customers"
              value={integer.format(result.customers)}
              caption="IBM Telco dataset"
            />
            <Metric
              label="Observed churn share"
              value={percent(result.churn)}
              caption="Across customers with known labels"
            />
            <Metric
              label="Exposure proxy"
              value={numeric(result.exposure)}
              caption="Source charge units"
            />
          </div>
          <Bars
            title="Model risk distribution"
            rows={result.risks
              .toSorted((a, b) => riskOrder.indexOf(a.label) - riskOrder.indexOf(b.label))
              .map(({ label, count }) => ({
                label,
                value: count,
                display: integer.format(count),
                color: `risk-${label}`,
              }))}
          />
        </>
      );
    case "prediction":
    case "explain":
      return (
        <>
          <div className="metric-grid">
            <Metric
              label="Calibrated churn propensity"
              value={percent(result.probability)}
              caption="No forward prediction horizon"
            />
            <Metric
              label="Model risk category"
              value={result.risk}
              caption={`Decision threshold ${percent(result.threshold)}`}
            />
          </div>
          {result.explanation ? (
            <>
              <p className="model-note">
                Baseline {fmt.format(result.explanation.baseline)} · output{" "}
                {fmt.format(result.explanation.output)} ·{" "}
                {result.explanation.scale.replaceAll("_", " ")}
              </p>
              <Bars
                title="Largest contributions to the raw score"
                rows={result.explanation.features.map(({ label, value }) => ({
                  label,
                  value,
                  display: `${value >= 0 ? "+" : "−"}${Math.abs(value).toFixed(3)}`,
                  color: value >= 0 ? "risk-high" : "risk-low",
                }))}
              />
            </>
          ) : (
            <p className="model-note">
              Frozen model {result.model}. Inputs in this preview are illustrative.
            </p>
          )}
          {result.warnings.length > 0 && <p className="model-note">{result.warnings.join(" ")}</p>}
        </>
      );
    case "segments":
      return <SegmentPlot result={result} selectCustomer={selectCustomer} />;
    case "profile":
      return (
        <>
          <p className="model-note">Public benchmark customer {result.id}</p>
          <div className="metric-grid">
            <Metric
              label="Model propensity"
              value={percent(result.probability)}
              caption={result.risk ?? "Risk unavailable"}
            />
            <Metric
              label="Monthly charge"
              value={numeric(result.charge)}
              caption="Source charge units"
            />
            <Metric
              label="Segment"
              value={result.segment ?? "Unavailable"}
              caption={result.tier ?? "Value tier unavailable"}
            />
          </div>
          <p className="model-note">
            {result.contract ?? "Contract unavailable"} · {result.tenure ?? "Unknown"} months tenure
          </p>
          {result.recommendation && <p className="model-note">{result.recommendation}</p>}
        </>
      );
    case "exposure":
      return (
        <>
          <div className="metric-grid">
            <Metric
              label="Exposure proxy"
              value={numeric(result.exposure)}
              caption="Propensity × listed monthly charge"
            />
            <Metric
              label="Listed monthly charges"
              value={numeric(result.listed)}
              caption="Source charge units. Currency unspecified."
            />
          </div>
          <Bars
            title="Exposure by segment"
            rows={result.groups.map(({ label, exposure }) => ({
              label,
              value: exposure,
              display: fmt.format(exposure),
            }))}
          />
        </>
      );
    case "plan":
      return (
        <>
          <div className="metric-grid">
            <Metric
              label="Selected customers"
              value={integer.format(result.selected)}
              caption={`Of ${integer.format(result.eligible)} eligible`}
            />
            <Metric
              label="Scenario spend"
              value={numeric(result.spent)}
              caption={`Budget ${fmt.format(result.budget)} units`}
            />
            <Metric
              label="Modeled net benefit"
              value={numeric(result.net)}
              caption="Assumption-based estimate"
            />
          </div>
          <p className="model-note">
            With {result.capacity} available contacts, a {result.cost}-unit contact cost and{" "}
            {result.effect}% assumed effectiveness, modeled contribution is{" "}
            {fmt.format(result.benefit)} source units.
          </p>
        </>
      );
  }
}

function SegmentPlot({
  result,
  selectCustomer,
}: {
  result: Extract<Preview, { kind: "segments" }>;
  selectCustomer: (ref: string) => void;
}) {
  const [selected, setSelected] = useState("");
  const [customer, setCustomer] = useState("");
  const examples = result.points.filter((point) => !selected || point.segment === selected);
  const bound = (key: "x" | "y") =>
    Math.max(1, ...result.points.map((point) => Math.abs(point[key])));
  const ratio = Math.min(265 / bound("x"), 110 / bound("y"));
  return (
    <div className="segment-plot">
      <div className="plot-filters" aria-label="Filter projection">
        <button
          type="button"
          aria-pressed={!selected}
          onClick={() => {
            setSelected("");
            setCustomer("");
          }}
        >
          All segments
        </button>
        {result.groups.map((group, index) => (
          <button
            type="button"
            key={group.id}
            aria-pressed={selected === group.id}
            onClick={() => {
              setSelected(group.id);
              setCustomer("");
            }}
          >
            <i style={{ backgroundColor: palette[index % palette.length] }} />
            {group.id} · {integer.format(group.size)}
          </button>
        ))}
      </div>
      <svg
        viewBox="0 0 620 262"
        role="img"
        aria-label={`PCA component one versus component two for ${examples.length} sampled benchmark customers. Segment filters and customer selection follow.`}
      >
        <path
          d="M28 132H590 M310 18V238 M28 68H590 M28 195H590 M170 18V238 M450 18V238"
          className="plot-grid"
        />
        <text x="561" y="253">
          PC1
        </text>
        <text x="316" y="18">
          PC2
        </text>
        {examples.map((point) => (
          <circle
            key={point.id}
            cx={310 + point.x * ratio}
            cy={132 - point.y * ratio}
            r={point.id === customer ? 5 : 3}
            fill={
              palette[
                Math.max(
                  0,
                  result.groups.findIndex((group) => group.id === point.segment),
                ) % palette.length
              ]
            }
            opacity={point.id === customer ? 1 : 0.76}
          />
        ))}
      </svg>
      <p className="model-note">
        {examples.length} displayed points. PC1 and PC2 explain{" "}
        {percent(result.variance[0] ?? null)} and {percent(result.variance[1] ?? null)} of variance.
      </p>
      <ul className="segment-key">
        {result.groups.map((group) => (
          <li key={group.id}>
            <strong>{group.id}</strong> {group.name}
          </li>
        ))}
      </ul>
      <div className="point-action">
        <label>
          Sample customer
          <select value={customer} onChange={(event) => setCustomer(event.target.value)}>
            <option value="">Select a customer</option>
            {examples.map((point) => (
              <option value={point.id} key={point.id}>
                {point.segment} · {point.id}
              </option>
            ))}
          </select>
        </label>
        <button
          className="site-button button-outlined"
          type="button"
          disabled={!customer}
          onClick={() => selectCustomer(customer)}
        >
          Open profile <ArrowUpRight size={15} />
        </button>
      </div>
    </div>
  );
}
