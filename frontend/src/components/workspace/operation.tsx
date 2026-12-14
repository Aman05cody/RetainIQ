"use client";

import { useActionState, useEffect, useRef, useState, type ReactNode } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { submitWorkspace } from "@/lib/workspace/actions";
import type { components } from "@/types/platform.generated";
import { Details, numeric, pct, Risk, Table } from "./primitives";

type Schema = components["schemas"];

export function FeatureInputs({ features }: { features?: Schema["Features"] }) {
  return (
    <>
      <label>
        Tenure in months
        <input
          type="number"
          name="tenure_months"
          min="0"
          max="2147483647"
          required
          defaultValue={features?.tenure_months ?? 24}
        />
      </label>
      <label>
        Listed monthly charge
        <input
          type="number"
          name="monthly_charges"
          min="0"
          step=".01"
          required
          defaultValue={
            typeof features?.monthly_charges === "number" ? features.monthly_charges : 62.4
          }
        />
      </label>
      <label>
        Contract
        <select name="contract" defaultValue={features?.contract ?? "Month-to-month"}>
          <option>Month-to-month</option>
          <option>One year</option>
          <option>Two year</option>
        </select>
      </label>
      <label>
        Internet service
        <select name="internet_service" defaultValue={features?.internet_service ?? "DSL"}>
          <option>DSL</option>
          <option>Fiber optic</option>
          <option>No</option>
        </select>
      </label>
    </>
  );
}

export function Shap({ data }: { data: Schema["Explanation"] }) {
  const items = Object.entries(data.all_contributions).sort(
    (a, b) => Math.abs(b[1]) - Math.abs(a[1]),
  );
  const max = Math.max(0.01, ...items.map(([, value]) => Math.abs(value)));
  let cumulative = data.baseline;
  const waterfall = [];
  for (const [name, value] of items) {
    const from = cumulative;
    cumulative += value;
    waterfall.push({ name, value, from, to: cumulative });
  }
  const min = Math.min(data.baseline, ...waterfall.map((row) => row.to));
  const range = Math.max(0.001, Math.max(data.baseline, ...waterfall.map((row) => row.to)) - min);
  return (
    <div className="work-shap">
      <p>{data.summary}</p>
      <p className="work-muted">
        Baseline {numeric(data.baseline)} · Output {numeric(data.raw_output)} ·{" "}
        {data.scale.replaceAll("_", " ")}. Contributions describe model associations.
      </p>
      <details>
        <summary>SHAP waterfall</summary>
        <ul>
          {waterfall.map((row) => (
            <li key={row.name}>
              <span>{row.name.replaceAll("_", " ")}</span>
              <i>
                <b
                  style={{
                    marginLeft: `${((Math.min(row.to, row.from) - min) / range) * 100}%`,
                    width: `${(Math.abs(row.value) / range) * 100}%`,
                    background: row.value < 0 ? "#5cd3b0" : "#f08098",
                  }}
                />
              </i>
              <strong>{row.to.toFixed(3)}</strong>
            </li>
          ))}
        </ul>
      </details>
      <ul>
        {items.map(([name, value]) => (
          <li key={name}>
            <span>{name.replaceAll("_", " ")}</span>
            <i>
              <b
                style={{
                  width: `${(Math.abs(value) / max) * 100}%`,
                  background: value < 0 ? "#5cd3b0" : "#f08098",
                }}
              />
            </i>
            <strong>
              {value >= 0 ? "+" : ""}
              {value.toFixed(3)}
            </strong>
          </li>
        ))}
      </ul>
    </div>
  );
}
export function Prediction({ data }: { data: Schema["Prediction"] }) {
  return (
    <div className="work-result">
      <div className="result-stats">
        <div>
          <small>Calibrated propensity</small>
          <strong>{pct(data.churn_probability)}</strong>
        </div>
        <div>
          <small>Risk category</small>
          <Risk value={data.risk_category} />
        </div>
        <div>
          <small>Decision threshold</small>
          <strong>{pct(data.decision_threshold)}</strong>
        </div>
      </div>
      <p className="work-muted">
        Predicted class {data.predicted_class} · Model {data.model_version}. Benchmark propensity
        has no forward prediction horizon.
      </p>
      {data.warnings.length > 0 && (
        <ul>
          {data.warnings.map((w) => (
            <li key={w}>{w}</li>
          ))}
        </ul>
      )}
      {data.explanation && <Shap data={data.explanation} />}
    </div>
  );
}

export function Operation(props: {
  scope: string;
  operation: string;
  button: string;
  children: ReactNode;
  resettable?: boolean;
  allowPlanDownload?: boolean;
  base?: string;
}) {
  const [revision, setRevision] = useState(0);
  return (
    <OperationForm
      key={revision}
      {...props}
      reset={props.resettable ? () => setRevision(revision + 1) : undefined}
    />
  );
}

function OperationForm({
  scope,
  operation,
  button,
  children,
  reset,
  allowPlanDownload,
  base = "/dashboard",
}: {
  reset?: () => void;
  allowPlanDownload?: boolean;
  base?: string;
  scope: string;
  operation: string;
  button: string;
  children: ReactNode;
}) {
  const [state, action, pending] = useActionState(submitWorkspace.bind(null, scope, operation), {});
  return (
    <>
      <form className="work-form work-operation" action={action}>
        {children}
        <button className="work-button primary" disabled={pending}>
          {pending ? "Working…" : button}
        </button>
        {reset && (
          <button type="button" className="work-button" onClick={reset}>
            Reset
          </button>
        )}
      </form>
      <div aria-live="polite" className="operation-response">
        {state.error && (
          <p className="work-alert" role="alert">
            {state.error}
          </p>
        )}
        {state.success && <p>{state.success}</p>}
        {state.prediction && <Prediction data={state.prediction} />}
        {state.batch && <BatchResults items={state.batch.items} />}
        {state.prediction && (
          <button
            type="button"
            className="work-button"
            onClick={() => {
              if (state.prediction) exportPredictions([state.prediction]);
            }}
          >
            Export prediction CSV
          </button>
        )}
        {state.job && (
          <p>
            Job {state.job.status}.{" "}
            <Link href={`/workspace/settings?job=${state.job.id}#activity`}>
              View background activity
            </Link>
          </p>
        )}
        {state.simulation && (
          <div className="work-result">
            <p className="work-muted">
              Model sensitivity only. These results do not establish a causal effect or a forecast
              horizon.
            </p>
            <div className="work-two">
              <div>
                <h3>Original</h3>
                <Prediction data={state.simulation.original} />
                <p>Charge exposure {numeric(state.simulation.original_exposure_proxy)}</p>
              </div>
              <div>
                <h3>Modified</h3>
                <Prediction data={state.simulation.modified} />
                <p>Charge exposure {numeric(state.simulation.modified_exposure_proxy)}</p>
              </div>
            </div>
            <p>Propensity change {pct(state.simulation.probability_delta).replace("%", " pp")}</p>
            <Details
              record={{
                changes: state.simulation.applied_modifications,
                contribution_deltas: state.simulation.contribution_deltas,
                validation_warnings: state.simulation.warnings,
              }}
            />
          </div>
        )}
        {state.scenario && (
          <PlanResult
            data={state.scenario}
            sensitivity={state.sensitivity ?? []}
            base={base}
            allowDownload={!!allowPlanDownload}
          />
        )}
        {state.quality && <Details record={state.quality} />}
      </div>
    </>
  );
}

export function UploadInput({ importing = false }: { importing?: boolean }) {
  const input = useRef<HTMLInputElement>(null);
  return (
    <>
      <label
        className="work-upload"
        onDragOver={(event) => event.preventDefault()}
        onDrop={(event) => {
          event.preventDefault();
          if (input.current && event.dataTransfer.files.length)
            input.current.files = event.dataTransfer.files;
        }}
      >
        Drop a CSV here or choose a file
        <input ref={input} type="file" name="csv" accept=".csv,text/csv" required />
      </label>
      {importing && (
        <label className="work-checkbox">
          <input type="checkbox" name="confirmed" required /> I reviewed the file and confirm the
          import
        </label>
      )}
    </>
  );
}

export function RefreshJobs({ active }: { active: boolean }) {
  const router = useRouter();
  useEffect(() => {
    if (!active) return;
    const timer = setInterval(() => {
      if (!document.hidden) router.refresh();
    }, 4500);
    return () => clearInterval(timer);
  }, [active, router]);
  return (
    <button className="work-button" type="button" onClick={() => router.refresh()}>
      Refresh jobs
    </button>
  );
}

type BatchItem = Schema["Predictions"]["items"][number];

function downloadCsv(filename: string, rows: (string | number)[][]) {
  const escape = (item: string | number) => {
    const raw = String(item);
    const safe = typeof item === "string" && /^[\s]*[=+\-@]/.test(raw) ? "'" + raw : raw;
    return '"' + safe.replaceAll('"', '""') + '"';
  };
  const contents = rows.map((row) => row.map(escape).join(",")).join("\r\n") + "\r\n";
  const url = URL.createObjectURL(new Blob([contents], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function exportPredictions(items: BatchItem[]) {
  downloadCsv("retainiq-predictions.csv", [
    ["customer_ref", "propensity", "risk", "class", "decision_threshold", "model_version", "error"],
    ...items.map((item) =>
      "error" in item
        ? ["", "", "", "", "", "", item.error.code]
        : [
            item.customer_id ?? "",
            item.churn_probability,
            item.risk_category,
            item.predicted_class,
            item.decision_threshold,
            item.model_version,
            "",
          ],
    ),
  ]);
}

function BatchResults({ items }: { items: BatchItem[] }) {
  return (
    <div className="work-result">
      <Table
        headers={["Customer", "Propensity", "Risk", "Model"]}
        rows={items.map((item) =>
          "error" in item
            ? [item.error.message, "—", "—", "—"]
            : [
                item.customer_id ?? "—",
                pct(item.churn_probability),
                <Risk key="risk" value={item.risk_category} />,
                item.model_version,
              ],
        )}
      />
      {items.some((item) => !("error" in item) && item.explanation) && (
        <details>
          <summary>Batch explanations</summary>
          {items.map(
            (item, index) =>
              !("error" in item) &&
              item.explanation && (
                <details key={index}>
                  <summary>{item.customer_id ?? `Prediction ${index + 1}`}</summary>
                  <Shap data={item.explanation} />
                </details>
              ),
          )}
        </details>
      )}
      <button type="button" className="work-button" onClick={() => exportPredictions(items)}>
        Export predictions CSV
      </button>
    </div>
  );
}

function PlanResult({
  data,
  sensitivity,
  base,
  allowDownload,
}: {
  data: Schema["SnapshotAnalytics"];
  sensitivity: { effect: number; selected: unknown; net: unknown }[];
  base: string;
  allowDownload: boolean;
}) {
  const m = data.metrics;
  const refs = Array.isArray(m.selected_refs)
    ? m.selected_refs.filter(
        (id): id is string => typeof id === "string" && /^[0-9a-f-]{24,36}$/i.test(id),
      )
    : [];
  return (
    <div className="work-result">
      <Details
        record={{
          selected: m.selected,
          eligible: m.eligible,
          expenditure: m.spent,
          retained_value: m.retained_value,
          net_benefit: m.net_benefit,
          model_roi: pct(m.roi),
          budget_utilization: pct(m.budget_utilization),
          team_utilization: pct(m.capacity_utilization),
          assumptions: m.assumptions,
          limitations: m.limitations,
        }}
      />
      {sensitivity.length > 0 && (
        <Table
          headers={["Assumed effectiveness", "Selected", "Net benefit"]}
          rows={sensitivity.map((row) => [
            pct(row.effect),
            numeric(row.selected),
            numeric(row.net),
          ])}
        />
      )}
      {refs.length > 0 && (
        <details>
          <summary>Selected customers ({refs.length})</summary>
          <ul>
            {refs.map((ref) => (
              <li key={ref}>
                <Link className="customer-link" href={`${base}/customers/${ref}`}>
                  {ref}
                </Link>
              </li>
            ))}
          </ul>
        </details>
      )}
      {allowDownload && refs.length > 0 && (
        <button
          type="button"
          className="work-button"
          onClick={() =>
            downloadCsv("retainiq-retention-plan.csv", [
              ["customer_ref"],
              ...refs.map((ref) => [ref]),
            ])
          }
        >
          Export selected plan
        </button>
      )}
    </div>
  );
}
