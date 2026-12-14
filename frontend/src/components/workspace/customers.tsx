import Link from "next/link";
import { ArrowRight, ChevronLeft, ChevronRight } from "lucide-react";
import type { CustomerFilters } from "@/lib/api/platform";
import { queryString } from "@/lib/workspace/filters";
import type { Workspace } from "@/lib/workspace/scope";
import {
  Details,
  Empty,
  Heading,
  label,
  Metric,
  numeric,
  Panel,
  pct,
  Risk,
  Table,
} from "./primitives";
import { FilterForm } from "./overview";
import { FeatureInputs, Operation, Prediction, Shap } from "./operation";
import { CustomerTable } from "./customer-table";

export async function Customers({
  context,
  filters,
}: {
  context: Workspace;
  filters: CustomerFilters;
}) {
  const { base, api, demo, canWrite } = context;
  const page = await api.customers(filters);
  const target = (offset: number) => `${base}/customers?${queryString({ ...filters, offset })}`;
  return (
    <>
      <Heading
        label="Customers"
        description="Explore the customer portfolio, filter model risk, and review individual profiles."
        actions={
          !demo && canWrite ? (
            <Link className="work-button" href={base + "/reports?kind=customers"}>
              Export customers
            </Link>
          ) : undefined
        }
      />
      <Panel
        title="Customer directory"
        description={
          demo ? "Read-only IBM Telco benchmark" : "Customer records scoped to this organization"
        }
      >
        <FilterForm full filters={filters} action={base + "/customers"} />
        <CustomerTable key={target(page.offset)} items={page.items} base={base} demo={demo} />
        <div className="work-pagination">
          <span>
            {page.items.length
              ? `Showing ${page.offset + 1}–${page.offset + page.items.length}`
              : "No matching customers"}
          </span>
          {page.offset > 0 && (
            <Link className="work-button" href={target(Math.max(0, page.offset - page.limit))}>
              <ChevronLeft size={14} /> Previous
            </Link>
          )}
          {page.next_offset !== null && (
            <Link className="work-button" href={target(page.next_offset)}>
              Next <ChevronRight size={14} />
            </Link>
          )}
        </div>
      </Panel>
      {canWrite && (
        <Panel title="Add manual customer">
          <Operation scope={base.slice(1)} operation="create" button="Create customer">
            <label>
              Source key
              <input name="source_key" required maxLength={96} />
            </label>
            <FeatureInputs />
          </Operation>
        </Panel>
      )}
    </>
  );
}

export async function CustomerDetail({
  context,
  id,
  explain,
}: {
  context: Workspace;
  id: string;
  explain: boolean;
}) {
  const { api, base, canArchive, canWrite } = context;
  const data = await api.customer360(id, explain);
  const customer = data.customer;
  const scope = base.slice(1);
  const history = api.history ? await api.history(id) : [];
  const source = customer.import_id;
  return (
    <>
      <Heading
        label="Customer 360"
        description={`Customer ${customer.customer_ref}`}
        actions={
          <>
            <Link
              className="work-button primary"
              href={`${base}/simulator?customer=${encodeURIComponent(id)}`}
            >
              Simulate changes
            </Link>
            <Link
              className="work-button"
              href={`${base}/copilot?customer=${encodeURIComponent(id)}`}
            >
              Ask Copilot
            </Link>
            <Link className="work-button" href={base + "/customers"}>
              Back to customers
            </Link>
          </>
        }
      />
      <div className="work-metrics">
        <Metric
          title="Churn propensity"
          value={pct(customer.propensity)}
          note={label(customer.risk_category)}
        />
        <Metric
          title="Monthly charges"
          value={numeric(customer.features.monthly_charges)}
          note={customer.currency_code ?? "Source charge units"}
        />
        <Metric
          title="Exposure proxy"
          value={numeric(customer.exposure_proxy)}
          note="Propensity × recorded monthly charge"
        />
        <Metric
          title="Retention priority"
          value={numeric(customer.priority_rank)}
          note={`Segment ${label(customer.segment_id)} · ${label(customer.value_tier)} value`}
        />
      </div>
      <div className="work-two">
        <Panel title="Subscription profile">
          <Details record={customer.features} />
        </Panel>
        <Panel title="Context and recommendations">
          {data.recommendation ? (
            <Details record={data.recommendation} />
          ) : (
            <Empty>There is no retention recommendation for this record yet.</Empty>
          )}
          <p className="work-muted">
            Model {data.model_version ?? "unavailable"} · Segmentation{" "}
            {data.segmentation_version ?? "unavailable"}
          </p>
          <p>
            Observed outcome{" "}
            {customer.observed_churn === null
              ? "unavailable"
              : customer.observed_churn
                ? "churned"
                : "retained"}
          </p>
          {data.warnings.length > 0 && (
            <ul>
              {data.warnings.map((w) => (
                <li key={w}>{w}</li>
              ))}
            </ul>
          )}
        </Panel>
      </div>
      <Panel
        title="Model explanation"
        description="Individual SHAP values in raw model units"
        action={
          !explain ? (
            <Link className="work-button primary" href={`${base}/customers/${id}?explain=true`}>
              Calculate SHAP <ArrowRight size={14} />
            </Link>
          ) : undefined
        }
      >
        {data.explanation ? (
          <Shap data={data.explanation} />
        ) : (
          <Empty>Calculate an explanation to see the features associated with this score.</Empty>
        )}
      </Panel>
      {data.latest_prediction && (
        <Panel title="Latest saved prediction">
          <Prediction data={data.latest_prediction} />
        </Panel>
      )}
      {history.length > 0 && (
        <Panel title="Prediction history">
          <Table
            headers={["Timestamp", "Propensity", "Risk", "Model"]}
            rows={history.map((row) => [
              row.prediction_timestamp,
              pct(row.churn_probability),
              <Risk key="risk" value={row.risk_category} />,
              row.model_version,
            ])}
          />
        </Panel>
      )}
      {canWrite && (
        <Panel title="Workspace actions">
          <Operation scope={scope} operation="score" button="Save new prediction">
            <input type="hidden" name="customer" value={id} />
            <label className="work-checkbox">
              <input type="checkbox" name="explain" /> Include explanation
            </label>
          </Operation>
          {!source && (
            <>
              <Operation scope={scope} operation="edit" button="Update customer">
                <input type="hidden" name="customer" value={id} />
                <FeatureInputs features={customer.features} />
              </Operation>
              {canArchive && (
                <details>
                  <summary className="work-button">Archive customer</summary>
                  <Operation scope={scope} operation="archive" button="Confirm archive">
                    <input type="hidden" name="customer" value={id} />
                    <label>
                      Type ARCHIVE to confirm
                      <input name="confirm" pattern="ARCHIVE" required />
                    </label>
                  </Operation>
                </details>
              )}
            </>
          )}
        </Panel>
      )}
    </>
  );
}
