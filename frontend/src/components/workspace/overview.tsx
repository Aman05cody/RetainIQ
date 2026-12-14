import Link from "next/link";
import {
  ArrowUpRight,
  ChartNoAxesCombined,
  CircleAlert,
  Coins,
  UsersRound,
  Download,
} from "lucide-react";
import type { Workspace } from "@/lib/workspace/scope";
import type { CustomerFilters } from "@/lib/api/platform";
import { CompareChart, RiskChart } from "./charts";
import {
  Empty,
  Heading,
  label,
  Metric,
  numeric,
  Panel,
  pct,
  Risk,
  riskColor,
  risks,
  Table,
} from "./primitives";

const chartColors = ["#8b72ed", "#aa98fb", "#6b59c9", "#64c7c5"];
type Row = Record<string, unknown>;
export function asRecord(value: unknown): Row {
  return typeof value === "object" && value !== null && !Array.isArray(value) ? (value as Row) : {};
}
export function chart(rows: Row[], column: string, field = "group", factor = 1) {
  return rows.flatMap((row, index) =>
    typeof row[column] === "number" && Number.isFinite(row[column])
      ? [
          {
            name: label(row[field]),
            amount: row[column] * factor,
            color: chartColors[index % chartColors.length],
          },
        ]
      : [],
  );
}
export function distribution(value: unknown) {
  return Object.entries(asRecord(value)).map(([group, amount]) => ({ group, amount }));
}

export function FilterForm({
  filters,
  full = false,
  action,
}: {
  filters: CustomerFilters;
  full?: boolean;
  action: string;
}) {
  return (
    <form className="filter-bar" action={action}>
      {full && (
        <label>
          Customer search
          <input
            name="search"
            defaultValue={filters.search ?? ""}
            maxLength={64}
            placeholder="Reference or source key"
          />
        </label>
      )}
      <label>
        Risk
        <select name="risk_category" defaultValue={filters.risk_category ?? ""}>
          <option value="">All risk groups</option>
          {risks.map((risk) => (
            <option key={risk} value={risk}>
              {risk}
            </option>
          ))}
        </select>
      </label>
      <label>
        Contract
        <select name="contract" defaultValue={filters.contract ?? ""}>
          <option value="">All contracts</option>
          {["Month-to-month", "One year", "Two year"].map((value) => (
            <option key={value}>{value}</option>
          ))}
        </select>
      </label>
      <label>
        Segment
        <input
          name="segment_id"
          placeholder="Any segment"
          pattern="S[0-9]{2}"
          maxLength={3}
          defaultValue={filters.segment_id ?? ""}
        />
      </label>
      {full && (
        <>
          <label>
            Min. tenure
            <input
              name="min_tenure"
              type="number"
              min="0"
              step="1"
              defaultValue={filters.min_tenure ?? ""}
            />
          </label>
          <label>
            Value tier
            <select name="value_tier" defaultValue={filters.value_tier ?? ""}>
              <option value="">Any value tier</option>
              {["low", "standard", "high", "premium", "unknown"].map((value) => (
                <option key={value}>{value}</option>
              ))}
            </select>
          </label>
          <label>
            Min. charge
            <input
              name="min_charge"
              type="number"
              min="0"
              step=".01"
              defaultValue={filters.min_charge ?? ""}
            />
          </label>
          <label>
            Max. charge
            <input
              name="max_charge"
              type="number"
              min="0"
              step=".01"
              defaultValue={filters.max_charge ?? ""}
            />
          </label>
          <label>
            Sort by
            <select name="sort" defaultValue={filters.sort ?? "id"}>
              <option value="id">Reference</option>
              <option value="risk">Risk</option>
              <option value="charges">Charges</option>
              <option value="tenure">Tenure</option>
              <option value="priority">Priority</option>
            </select>
          </label>
          <label>
            Order
            <select name="desc" defaultValue={String(filters.desc ?? false)}>
              <option value="false">Ascending</option>
              <option value="true">Descending</option>
            </select>
          </label>
        </>
      )}
      <button className="work-button">Apply filters</button>
      <Link className="work-button subtle" href={action}>
        Reset
      </Link>
    </form>
  );
}

export function PriorityTable({ rows, base }: { rows: Row[]; base: string }) {
  return (
    <Table
      headers={["Rank", "Customer", "Risk", "Value tier", "Propensity", "Charge exposure"]}
      rows={rows.map((row) => [
        numeric(row.priority_rank),
        typeof row.customer_ref === "string" ? (
          <Link
            className="customer-link"
            href={`${base}/customers/${encodeURIComponent(row.customer_ref)}`}
          >
            {row.customer_ref.slice(0, 12)} <ArrowUpRight size={13} />
          </Link>
        ) : (
          "—"
        ),
        <Risk key="risk" value={row.risk_category} />,
        label(row.value_tier),
        pct(row.propensity),
        numeric(row.exposure_proxy),
      ])}
    />
  );
}

export async function Overview({
  context,
  filters,
}: {
  context: Workspace;
  filters: CustomerFilters;
}) {
  const { api, base, demo } = context;
  const [bundle, model] = await Promise.all([
    api.workspaceOverview(filters),
    api.model().then(
      (value) => ({ status: "fulfilled" as const, value }),
      () => ({ status: "rejected" as const }),
    ),
  ]);
  const { overview, contracts, segments, priority } = bundle;
  const exposure = bundle["exposure-by-segment"],
    matrix = bundle["risk-value-matrix"];
  const m = overview.metrics;
  const r = asRecord(m.risk_distribution);
  const riskData = risks.flatMap((name) =>
    typeof r[name] === "number" ? [{ name, amount: r[name], color: riskColor[name] }] : [],
  );
  const groups = (entry: typeof overview) => entry.groups ?? [];
  const unit = demo ? "Source charge units" : "Recorded charge units";
  return (
    <>
      <Heading
        label="Executive Overview"
        description="Monitor customer health, understand risk, and prioritize retention."
        actions={
          <Link className="work-button" href={`${base}/reports`}>
            <Download size={15} /> Reports
          </Link>
        }
      />
      <div className="work-toolbar">
        <div>
          <span className="snapshot-dot" />{" "}
          {demo ? "IBM Telco · benchmark snapshot" : "Workspace snapshot"}
        </div>
        <details>
          <summary className="work-button">Cohort filters</summary>
          <FilterForm action={base} filters={filters} />
        </details>
      </div>
      <div className="work-metrics">
        <Metric
          title="Total customers"
          value={numeric(m.customers)}
          note="In the selected cohort"
          icon={<UsersRound size={17} />}
        />
        <Metric
          title="Observed churn"
          value={pct(m.observed_churn_proportion)}
          note={`${numeric(m.observed_churned)} observed churn labels`}
          icon={<ChartNoAxesCombined size={17} />}
        />
        <Metric
          title="High-risk customers"
          value={numeric(m.high_risk_count)}
          note="High and critical risk groups"
          icon={<CircleAlert size={17} />}
        />
        <Metric
          title="Financial exposure"
          value={numeric(m.exposure_proxy)}
          note={unit + " · proxy"}
          icon={<Coins size={17} />}
        />
      </div>
      <div className="overview-charts">
        <Panel
          title="Churn by Contract"
          description="Observed churn share among customers with known labels"
          action={
            <Link className="panel-link" href={`${base}/revenue`}>
              Explore <ArrowUpRight size={14} />
            </Link>
          }
        >
          <CompareChart
            data={chart(groups(contracts), "observed_churn_proportion", "group", 100)}
            legend="Observed churn (%)"
          />
        </Panel>
        <Panel title="Risk Distribution" description="Calibrated model risk categories">
          <RiskChart data={riskData} total={numeric(m.customers)} />
        </Panel>
      </div>
      <Panel
        title="Priority Customers"
        description="Highest propensity-weighted recorded charge exposure"
        action={
          <Link className="panel-link" href={`${base}/customers?sort=priority`}>
            View customers <ArrowUpRight size={14} />
          </Link>
        }
      >
        <PriorityTable rows={groups(priority)} base={base} />
      </Panel>
      <div className="work-metrics">
        <Metric
          title="Observed retained"
          value={numeric(m.observed_retained_proxy)}
          note="With known outcomes"
        />
        <Metric title="Recorded monthly charges" value={numeric(m.charges_total)} note={unit} />
        <Metric
          title="High-value customers"
          value={numeric(m.high_value_count)}
          note="High and premium value tiers"
        />
        <Metric
          title="Segments"
          value={numeric(
            groups(segments).filter(
              (row) => typeof row.group === "string" && /^S[0-9]{2}$/.test(row.group),
            ).length,
          )}
          note="Observed in this snapshot"
        />
      </div>
      <div className="work-two">
        <Panel title="Customer Segments">
          <CompareChart data={chart(groups(segments), "customers")} legend="Customers" />
        </Panel>
        <Panel title="Customer Value">
          <CompareChart
            data={chart(distribution(m.value_distribution), "amount")}
            legend="Customers"
          />
        </Panel>
      </div>
      <div className="work-two">
        <Panel title="Exposure by Segment" description={unit}>
          <CompareChart data={chart(groups(exposure), "exposure_proxy")} legend="Exposure proxy" />
        </Panel>
        <Panel title="Risk–Value Matrix">
          <Matrix rows={groups(matrix)} />
        </Panel>
      </div>
      <Panel
        title="Model & Snapshot"
        action={
          <Link className="panel-link" href={`${base}/models`}>
            Model intelligence <ArrowUpRight size={14} />
          </Link>
        }
      >
        {model.status === "fulfilled" ? (
          <p>
            {model.value.family} · Version {model.value.version} · Threshold{" "}
            {pct(model.value.threshold)}. The snapshot describes cross-sectional propensity.
            Recorded charges have{" "}
            {demo ? "unspecified currency" : "the units available in the source"}.
          </p>
        ) : (
          <Empty>Model metadata is unavailable.</Empty>
        )}
        {overview.import_id && <p className="work-muted">Dataset import {overview.import_id}</p>}
      </Panel>
    </>
  );
}

export function Matrix({ rows }: { rows: Row[] }) {
  return (
    <Table
      headers={["Risk and value group", "Customers", "Exposure proxy"]}
      rows={rows.map((row) => [
        label(row.quadrant),
        numeric(row.customers),
        numeric(row.exposure_proxy),
      ])}
      empty="Quadrant thresholds are unavailable for this cohort."
    />
  );
}
