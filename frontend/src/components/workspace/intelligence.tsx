import { benchmarkDefaults, RetentionFields } from "./retention-fields";
import Link from "next/link";
import type { CustomerFilters } from "@/lib/api/platform";
import type { Workspace } from "@/lib/workspace/scope";
import { FilterForm, Matrix, PriorityTable, asRecord } from "./overview";
import { Empty, Heading, numeric, Panel } from "./primitives";
import { FeatureInputs, Operation } from "./operation";
import { MapView, type MapPoint, type Centroid } from "./map-view";

const finite = (value: unknown): value is number =>
  typeof value === "number" && Number.isFinite(value);
export async function IntelligenceMap({
  context,
  filters,
}: {
  context: Workspace;
  filters: CustomerFilters;
}) {
  const result = await context.api.map({ ...filters, points: 400 });
  const points = result.points.flatMap((row): MapPoint[] => {
    if (
      typeof row.customer_ref !== "string" ||
      !finite(row.pc1) ||
      !finite(row.pc2) ||
      !finite(row.pc3)
    )
      return [];
    return [
      {
        id: row.customer_ref,
        x: row.pc1,
        y: row.pc2,
        z: row.pc3,
        segment: String(row.segment_id ?? "Unknown"),
        risk: String(row.risk_category ?? "Unknown"),
        tier: String(row.value_tier ?? "Unknown"),
        contract: String(row.contract ?? "Unknown"),
        charge: finite(row.monthly_charges) ? row.monthly_charges : null,
        propensity: finite(row.propensity) ? row.propensity : null,
      },
    ];
  });
  const centroids = result.segments.flatMap((row): Centroid[] => {
    const c = asRecord(row.centroid);
    if (typeof row.segment_id !== "string" || ![c.pc1, c.pc2, c.pc3].every(finite)) return [];
    return [
      {
        id: row.segment_id,
        name: String(row.segment_name ?? row.segment_id),
        color:
          typeof row.color === "string" && /^#[0-9a-f]{6}$/i.test(row.color)
            ? row.color
            : "#c3b2fa",
        x: c.pc1 as number,
        y: c.pc2 as number,
        z: c.pc3 as number,
      },
    ];
  });
  return (
    <>
      <Heading
        label="Intelligence Map"
        description="Explore the fitted customer projection across three principal components."
      />
      <Panel title="Projection cohort">
        <FilterForm full action={context.base + "/map"} filters={filters} />
      </Panel>
      <Panel
        title="Customer projection"
        description={`Segmentation ${result.segmentation_version} · Deterministic sample capped at 400 customers`}
      >
        {points.length ? (
          <MapView
            points={points}
            centroids={centroids}
            variance={result.explained_variance_ratio}
            base={context.base}
            total={result.total}
          />
        ) : (
          <Empty>No PCA records are available for these filters.</Empty>
        )}
      </Panel>
      <Panel
        title="Segment centroids"
        description="Coordinates are in fitted PCA space. Nearby points may still differ along unshown dimensions."
      >
        {centroids.map((point) => (
          <p key={point.id}>
            {point.name} · PC1 {numeric(point.x)} · PC2 {numeric(point.y)} · PC3 {numeric(point.z)}
          </p>
        ))}
      </Panel>
    </>
  );
}

export async function Simulator({ context, id }: { context: Workspace; id: string }) {
  const source = id ? await context.api.customer360(id) : null;
  return (
    <>
      <Heading
        label="What-If Simulator"
        description="Compare a fixed baseline with a hypothetical change to actionable model features."
        actions={
          <Link className="work-button" href={context.base + "/customers"}>
            Select from customers
          </Link>
        }
      />
      <Panel
        title="Hypothetical feature changes"
        description="Changes are submitted only when you run the simulation. The stored profile is unaffected."
      >
        <Operation
          scope={context.base.slice(1)}
          operation="simulate"
          button="Run simulation"
          resettable
        >
          <label>
            Customer reference
            <input
              name="customer"
              defaultValue={id}
              maxLength={36}
              placeholder="Optional existing customer"
            />
          </label>
          {source ? (
            <p className="work-muted">
              Using {source.customer.customer_ref} as the baseline profile.
            </p>
          ) : (
            <fieldset className="work-fieldset">
              <legend>Baseline when no reference is supplied</legend>
              <FeatureInputs />
            </fieldset>
          )}
          <label>
            New contract
            <select name="next_contract">
              <option value="">Keep current</option>
              <option>Month-to-month</option>
              <option>One year</option>
              <option>Two year</option>
            </select>
          </label>
          <label>
            New listed charge
            <input name="next_charge" type="number" min="0" step=".01" placeholder="Keep current" />
          </label>
          <label>
            Technical support
            <select name="next_support">
              <option value="">Keep current</option>
              <option>Yes</option>
              <option>No</option>
            </select>
          </label>
          <label className="work-checkbox">
            <input name="explain" type="checkbox" defaultChecked /> Show SHAP changes
          </label>
        </Operation>
      </Panel>
    </>
  );
}

export async function Retention({
  context,
  filters,
}: {
  context: Workspace;
  filters: CustomerFilters;
}) {
  const { api, base } = context;
  const [priority, matrix, defaults] = await Promise.all([
    api.retention({ ...filters, limit: 12 }),
    api.analytics("risk-value-matrix", filters),
    context.organizationId
      ? api.retentionDefaults!(context.organizationId)
      : Promise.resolve(benchmarkDefaults),
  ]);
  return (
    <>
      <Heading
        label="Retention Studio"
        description="Allocate a modeled contact budget and explore exposure-prioritized candidates."
      />
      <Panel
        title="Plan assumptions"
        description="Effectiveness and financial horizon are assumptions. This workflow does not contact customers."
      >
        <Operation
          scope={base.slice(1)}
          operation="optimize"
          button="Calculate plan"
          resettable
          allowPlanDownload={context.canWrite}
          base={base}
        >
          <RetentionFields defaults={defaults} />
          <label>
            Eligible segment
            <input
              name="segment"
              pattern="S[0-9]{2}"
              defaultValue={filters.segment_id ?? ""}
              maxLength={3}
              placeholder="Any segment"
            />
          </label>
          <label>
            Eligible contract
            <select name="contract" defaultValue={filters.contract ?? ""}>
              <option value="">All</option>
              <option>Month-to-month</option>
              <option>One year</option>
              <option>Two year</option>
            </select>
          </label>
          <label className="work-checkbox">
            <input type="checkbox" name="retained" defaultChecked /> Restrict to observed retained
            customers
          </label>
          <label className="work-checkbox">
            <input type="checkbox" name="sensitivity" /> Compare effectiveness ±5 points
          </label>
        </Operation>
      </Panel>
      <Panel title="Priority queue" description="Ranked by propensity-weighted recorded charge">
        <FilterForm action={base + "/retention"} filters={filters} />
        <PriorityTable rows={priority.groups ?? []} base={base} />
      </Panel>
      <Panel title="Risk–Value Matrix">
        <Matrix rows={matrix.groups ?? []} />
      </Panel>
    </>
  );
}
