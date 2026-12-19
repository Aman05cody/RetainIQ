import { MonitoringPanels } from "./monitoring";
import { RetentionFields } from "./retention-fields";
import Link from "next/link";
import { ArrowUpRight, Download } from "lucide-react";
import type { Workspace } from "@/lib/workspace/scope";
import type { CustomerFilters } from "@/lib/api/platform";
import { TeamInvite } from "./team-invite";
import { openTestBilling, updateWorkspaceSettings } from "@/lib/workspace/auth";
import { asRecord, chart, distribution, FilterForm, Matrix } from "./overview";
import { CompareChart, Curve } from "./charts";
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
import { FeatureInputs, Operation, RefreshJobs, UploadInput } from "./operation";

export function Predictions({ context, references }: { context: Workspace; references?: string }) {
  const scope = context.base.slice(1);
  return (
    <>
      <Heading
        label="Predictions"
        description="Run calibrated propensity scores using the frozen model."
      />
      <div className="work-two">
        <Panel title="Single prediction" description="Enter model features for a new case">
          <Operation scope={scope} operation="predict" button="Calculate prediction">
            <FeatureInputs />
            <label className="work-checkbox">
              <input type="checkbox" name="explain" /> Include SHAP explanation
            </label>
          </Operation>
        </Panel>
        <Panel
          title="Batch predictions"
          description={`Use up to ${context.demo ? 8 : 32} existing customer references separated by commas or line breaks.`}
        >
          <Operation scope={scope} operation="batch" button="Score batch">
            <label>
              Customer references
              <textarea name="references" maxLength={1500} defaultValue={references ?? ""} />
            </label>
            <label>
              Customer-reference CSV
              <input type="file" name="batch_csv" accept=".csv,text/csv" />
            </label>
            <label className="work-checkbox">
              <input type="checkbox" name="explain" /> Include explanations
            </label>
            {context.canWrite && (
              <label className="work-checkbox">
                <input type="checkbox" name="persist" /> Save predictions in a background job
              </label>
            )}
          </Operation>
        </Panel>
      </div>
      <Panel title="Prediction history and CSV workflow">
        <p>
          Saved history is available in private Customer 360. For a CSV workflow, validate and
          import a dataset, then select its customer references for scoring.
        </p>
        <Link className="panel-link" href={context.base + "/datasets"}>
          Dataset workspace <ArrowUpRight size={14} />
        </Link>
      </Panel>
    </>
  );
}

export async function Segments({
  context,
  filters,
}: {
  context: Workspace;
  filters: CustomerFilters;
}) {
  const data = await context.api.segments(filters);
  const rows = data.groups ?? [];
  return (
    <>
      <Heading
        label="Customer Segments"
        description="Compare customer groups assigned by the fitted segmentation pipeline."
        actions={
          <Link className="work-button" href={context.base + "/map"}>
            Open Intelligence Map
          </Link>
        }
      />
      <Panel title="Cohort">
        <FilterForm action={context.base + "/segments"} filters={filters} />
      </Panel>
      <div className="work-two">
        <Panel title="Segment size">
          <CompareChart data={chart(rows, "customers")} legend="Customers" />
        </Panel>
        <Panel title="Observed churn by segment">
          <CompareChart
            data={chart(rows, "observed_churn_proportion", "group", 100)}
            legend="Observed churn (%)"
          />
        </Panel>
      </div>
      <Panel title="Segment profiles">
        <Table
          headers={[
            "Segment",
            "Customers",
            "Mean tenure",
            "Observed churn",
            "Mean propensity",
            "Mean charge",
            "Exposure proxy",
          ]}
          rows={rows.map((row) => [
            <Link
              key="record-link"
              className="panel-link"
              href={`${context.base}/customers?segment_id=${encodeURIComponent(label(row.group))}`}
            >
              {label(row.group)} · {label(row.segment_name)} <ArrowUpRight size={14} />
            </Link>,
            numeric(row.customers),
            numeric(row.mean_tenure),
            pct(row.observed_churn_proportion),
            pct(row.propensity_mean),
            numeric(row.charges_mean),
            numeric(row.exposure_proxy),
          ])}
        />
      </Panel>
      <Panel
        title="Risk profile heatmap"
        description="Share of each segment in the fitted model's risk bands."
      >
        <Table
          headers={["Segment", "Low", "Moderate", "High", "Critical"]}
          rows={rows.map((row) => {
            const counts = asRecord(row.risk_distribution);
            return [
              label(row.group),
              ...["low", "moderate", "high", "critical"].map((category) => {
                const count = typeof counts[category] === "number" ? counts[category] : 0;
                const share =
                  typeof row.customers === "number" && row.customers > 0
                    ? count / row.customers
                    : null;
                return (
                  <span
                    key={category}
                    className="segment-heat-cell"
                    style={{
                      backgroundColor: `color-mix(in srgb, var(--work-accent) ${(share ?? 0) * 30}%, var(--work-panel))`,
                    }}
                  >
                    {pct(share)}
                  </span>
                );
              }),
            ];
          })}
        />
      </Panel>
      {rows.map((row) => (
        <Panel key={label(row.group)} title={label(row.group) + " · " + label(row.segment_name)}>
          {typeof row.group === "string" && /^S\d{2}$/i.test(row.group) && (
            <Link className="panel-link" href={`${context.base}/copilot?segment=${row.group}`}>
              Ask Copilot about this segment
            </Link>
          )}
          <div className="work-two">
            <CompareChart
              data={chart(distribution(row.risk_distribution), "amount")}
              legend="Risk distribution"
            />
            <CompareChart
              data={chart(distribution(row.contract_distribution), "amount")}
              legend="Contracts"
            />
          </div>
        </Panel>
      ))}
    </>
  );
}

export async function Revenue({
  context,
  filters,
}: {
  context: Workspace;
  filters: CustomerFilters;
}) {
  const { api, base } = context;
  // The hosted benchmark API has a two-connection pool.
  const [data, top] = await Promise.all([
    api.revenue("exposure-by-segment", filters),
    api.revenue("top-exposure-customers", { ...filters, limit: 12 }),
  ]);
  const [concentration, matrix] = await Promise.all([
    api.revenue("concentration", filters),
    api.analytics("risk-value-matrix", filters),
  ]);
  const m = data.metrics;
  return (
    <>
      <Heading
        label="Revenue Intelligence"
        description="Recorded charges and model-based exposure in source charge units."
        actions={
          <Link className="work-button" href={base + "/retention"}>
            Open Retention Studio
          </Link>
        }
      />
      <Panel title="Cohort">
        <FilterForm action={base + "/revenue"} filters={filters} />
      </Panel>
      <div className="work-metrics">
        <Metric
          title="Recorded monthly charges"
          value={numeric(m.charges_total)}
          note="Observed charges"
        />
        <Metric
          title="Exposure proxy"
          value={numeric(m.exposure_proxy)}
          note="Propensity weighted · no forward horizon"
        />
        <Metric
          title="Top fifth exposure share"
          value={pct(concentration.metrics.top_fifth_exposure_share)}
          note="Measured concentration"
        />
        <Metric
          title="High-value customers"
          value={numeric(m.high_value_count)}
          note="High and premium tiers"
        />
      </div>
      <div className="work-two">
        <Panel title="Financial exposure by segment">
          <CompareChart data={chart(data.groups ?? [], "exposure_proxy")} legend="Exposure proxy" />
        </Panel>
        <Panel title="Value distribution">
          <CompareChart
            data={chart(distribution(m.value_distribution), "amount")}
            legend="Customers"
          />
        </Panel>
      </div>
      <Panel title="Highest exposure customers">
        <Table
          headers={["Customer", "Risk", "Propensity", "Exposure proxy"]}
          rows={(top.groups ?? []).map((row) => [
            <Link
              key="record-link"
              className="customer-link"
              href={`${base}/customers/${encodeURIComponent(label(row.customer_ref))}`}
            >
              {label(row.customer_ref)}
            </Link>,
            <Risk key="risk" value={row.risk_category} />,
            pct(row.propensity),
            numeric(row.exposure_proxy),
          ])}
        />
      </Panel>
      <Panel title="Risk–Value Matrix">
        <Matrix rows={matrix.groups ?? []} />
      </Panel>
    </>
  );
}

export async function Models({ context }: { context: Workspace }) {
  const { api } = context;
  const model = await api.model();
  const [evaluation, importance, features, card, monitoring] = await Promise.all([
    api.evaluation(model.version),
    api.globalExplanation(),
    api.featureSchema(model.version),
    api.modelCard(model.version),
    api.monitoring(),
  ]);
  const pairs = (value: unknown): [number, number][] =>
    Array.isArray(value)
      ? value.flatMap((entry) =>
          Array.isArray(entry) &&
          entry.length === 2 &&
          entry.every((value) => typeof value === "number" && Number.isFinite(value))
            ? [[entry[0], entry[1]] as [number, number]]
            : [],
        )
      : [];
  const reliability = Array.isArray(evaluation.validation_calibration)
    ? evaluation.validation_calibration.map(asRecord).map((row) => [row.mean, row.observed])
    : [];
  return (
    <>
      <Heading
        label="Model Intelligence"
        description="Frozen benchmark evaluation, feature definitions, and explainability."
      />
      <div className="work-metrics">
        <Metric title="Selected family" value={model.family} note={model.version} />
        <Metric title="Calibration" value={model.calibration} note="Fitted probability map" />
        <Metric
          title="Decision threshold"
          value={pct(model.threshold)}
          note="Selected on validation"
        />
        <Metric title="Feature set" value={model.feature_set} note="Frozen registered artifact" />
      </div>
      <div className="work-two">
        <Panel title="Decision validation">
          <Details record={asRecord(evaluation.validation)} />
        </Panel>
        <Panel title="Held-out evaluation">
          <Details record={asRecord(evaluation.held_out)} />
        </Panel>
      </div>
      <div className="work-two">
        <Panel title="Held-out ROC">
          <Curve
            title="ROC"
            xLabel="False positive rate"
            yLabel="True positive rate"
            points={pairs(evaluation.held_out_roc)}
          />
        </Panel>
        <Panel title="Held-out precision–recall">
          <Curve
            title="Precision–recall"
            xLabel="Recall"
            yLabel="Precision"
            points={pairs(evaluation.held_out_precision_recall)}
          />
        </Panel>
        <Panel title="Validation calibration">
          <Curve
            title="Reliability"
            xLabel="Mean predicted probability"
            yLabel="Observed proportion"
            points={pairs(reliability)}
          />
        </Panel>
        <Panel title="Training configuration" description={model.data_sha256}>
          <Details record={asRecord(evaluation.training_configuration)} />
          <Details record={asRecord(evaluation.training_split)} />
        </Panel>
      </div>
      <MonitoringPanels monitoring={monitoring} />
      <Panel title="Global SHAP">
        <Details record={importance} />
      </Panel>
      <div className="work-two">
        <Panel title="Feature schema">
          <Details record={features} />
        </Panel>
        <Panel title="Model card and limitations">
          <Details record={card} />
        </Panel>
      </div>
    </>
  );
}

export async function Datasets({ context, quality }: { context: Workspace; quality?: string }) {
  const { api, base, demo, canWrite } = context;
  const rows = api.datasets ? await api.datasets() : [];
  const preferred =
    !quality && context.organizationId
      ? await api.datasetPreference!(context.organizationId)
      : null;
  const shown = quality ?? preferred?.preferred_import_id;
  const report = shown && api.datasetQuality ? await api.datasetQuality(shown) : null;
  return (
    <>
      <Heading label="Datasets" description="Validate uploads and inspect dataset versions." />
      {demo ? (
        <Panel title="IBM Telco Customer Churn">
          <Empty>
            The public dashboard uses the read-only IBM Telco benchmark. Dataset uploads require a
            private workspace.
          </Empty>
          <Link href="/resources" className="panel-link">
            Benchmark methodology <ArrowUpRight size={14} />
          </Link>
        </Panel>
      ) : (
        <>
          <Panel title="Dataset versions">
            <Table
              headers={["Dataset", "Version", "Imported", "Accepted", "Quality"]}
              rows={rows.map((row) => [
                label(row.dataset),
                label(row.schema_version),
                label(row.created_at),
                numeric(row.accepted_rows),
                <Link
                  key="record-link"
                  className="panel-link"
                  href={`${base}/datasets?quality=${encodeURIComponent(label(row.dataset_id))}`}
                >
                  Quality report
                </Link>,
              ])}
            />
          </Panel>
          {report && (
            <Panel title="Data quality report">
              <Details record={report} />
            </Panel>
          )}
          {canWrite && (
            <div className="work-two">
              <Panel
                title="Validate CSV"
                description="Check the supported IBM-compatible header, invalid records and missing fields."
              >
                <Operation scope="workspace" operation="validate" button="Validate file">
                  <UploadInput />
                </Operation>
              </Panel>
              <Panel
                title="Import CSV"
                description="Queue an import after reviewing validation results."
              >
                <Operation scope="workspace" operation="import" button="Queue import">
                  <UploadInput importing />
                </Operation>
              </Panel>
            </div>
          )}
        </>
      )}
    </>
  );
}

export async function Reports({ context, kind }: { context: Workspace; kind?: string }) {
  const rows = context.api.reports ? await context.api.reports() : [];
  return (
    <>
      <Heading
        label="Reports"
        description="Generate and download workspace-scoped analytical exports."
      />
      <Panel title="Available reports">
        {context.demo ? (
          <Empty>
            This is the public benchmark. Report downloads require a signed-in private workspace.
          </Empty>
        ) : (
          <Table
            headers={["Report", "Format", "Created", "Expires", "Download"]}
            rows={rows.map((record) => [
              record.kind,
              record.format,
              record.created_at,
              record.expires_at,
              <a
                key="download"
                className="panel-link"
                href={`/workspace/reports/${record.id}/download`}
              >
                <Download size={14} /> Download
              </a>,
            ])}
          />
        )}
      </Panel>
      {context.canWrite && (
        <Panel title="Generate report">
          <Operation scope="workspace" operation="report" button="Queue report">
            <label>
              Report type
              <select name="kind" defaultValue={kind ?? "analytics"}>
                <option value="analytics">Executive summary</option>
                <option value="churn">Observed churn</option>
                <option value="segments">Customer segmentation</option>
                <option value="exposure">Financial exposure</option>
                <option value="retention">Retention planning</option>
                <option value="model">Model evaluation</option>
                <option value="customers">Customers</option>
                <option value="predictions">Predictions</option>
              </select>
            </label>
            <label>
              Format
              <select name="format">
                <option value="csv">CSV for spreadsheets</option>
                <option value="pdf">Branded PDF</option>
                <option value="json">JSON</option>
              </select>
            </label>
          </Operation>
        </Panel>
      )}
    </>
  );
}

export async function Settings({
  context,
  access,
  job,
}: {
  context: Workspace;
  access?: string;
  job?: string;
}) {
  const rows = context.api.jobs ? await context.api.jobs({ limit: 25 }) : [];
  const selected = rows.find((row) => row.id === job);
  const managers = context.role === "owner" || context.role === "admin";
  const members =
    managers && context.organizationId ? await context.api.members!(context.organizationId) : [];

  const defaults =
    managers && context.organizationId
      ? await context.api.retentionDefaults!(context.organizationId)
      : null;
  const [datasetPreference, datasets] =
    managers && context.organizationId
      ? await Promise.all([
          context.api.datasetPreference!(context.organizationId),
          context.api.datasets!(),
        ])
      : [null, []];
  const billing =
    context.role === "owner" && context.api.billingTestStatus
      ? await context.api.billingTestStatus()
      : null;
  return (
    <>
      <Heading label="Settings" description="Workspace membership and background activity." />
      <Panel title="Workspace profile">
        <Details record={{ workspace: context.name, member: context.person, role: context.role }} />
        {context.demo ? (
          <Link className="work-button" href="/workspace-login">
            Open private workspace
          </Link>
        ) : (
          <Link className="work-button" href="/workspace-select">
            Choose or create workspace
          </Link>
        )}
      </Panel>
      {!context.demo && (
        <>
          {access === "saved" && <p role="status">Settings saved.</p>}
          {access && access !== "saved" && (
            <p role="alert">The requested settings change was denied or could not be saved.</p>
          )}
          <Panel title="Personal profile">
            <form className="work-form" action={updateWorkspaceSettings}>
              <input type="hidden" name="operation" value="profile" />
              <label>
                Display name
                <input name="name" defaultValue={context.person} maxLength={100} required />
              </label>
              <button className="work-button">Save profile</button>
            </form>
          </Panel>
          <Panel title="Privacy">
            <form className="work-form" action={updateWorkspaceSettings}>
              <input type="hidden" name="operation" value="privacy" />
              <label className="work-checkbox">
                <input type="checkbox" name="history" defaultChecked={context.allowHistory} />{" "}
                Remember aggregate Copilot answers in this browser tab
              </label>
              <button className="work-button">Save privacy</button>
            </form>
          </Panel>

          {managers && (
            <>
              <Panel title="Organization">
                <form className="work-form" action={updateWorkspaceSettings}>
                  <input type="hidden" name="operation" value="rename" />
                  <label>
                    Workspace name
                    <input
                      name="name"
                      defaultValue={context.name}
                      minLength={2}
                      maxLength={100}
                      required
                    />
                  </label>
                  <button className="work-button">Save organization</button>
                </form>
              </Panel>
              <Panel title="Team permissions">
                <TeamInvite isOwner={context.role === "owner"} />
                {members.map((member) =>
                  member.role === "owner" ||
                  (member.role === "admin" && context.role !== "owner") ? (
                    <p key={member.user_id}>
                      {member.user_id} · {member.role}
                    </p>
                  ) : (
                    <form
                      key={member.user_id}
                      className="work-form"
                      action={updateWorkspaceSettings}
                    >
                      <input type="hidden" name="operation" value="member" />
                      <input type="hidden" name="user" value={member.user_id} />
                      <p>{member.user_id}</p>
                      <label>
                        Role
                        <select name="role" defaultValue={member.role}>
                          {context.role === "owner" && <option value="admin">Administrator</option>}
                          <option value="analyst">Analyst</option>
                          <option value="viewer">Viewer</option>
                        </select>
                      </label>
                      <label>
                        Access
                        <select name="active" defaultValue={member.active ? "yes" : "no"}>
                          <option value="yes">Active</option>
                          <option value="no">Disabled</option>
                        </select>
                      </label>
                      <label className="work-checkbox">
                        <input type="checkbox" name="confirmed" /> Confirm disabling access if
                        selected
                      </label>
                      <button className="work-button">Save member</button>
                    </form>
                  ),
                )}
              </Panel>
            </>
          )}
        </>
      )}
      {defaults && (
        <Panel
          title="Retention defaults"
          description="New scenarios use these starting assumptions. Values remain in source units."
        >
          <form className="work-form" action={updateWorkspaceSettings}>
            <input type="hidden" name="operation" value="retention" />
            <RetentionFields defaults={defaults} />
            <button className="work-button">Save retention defaults</button>
          </form>
        </Panel>
      )}
      {datasetPreference && (
        <Panel
          title="Dataset preference"
          description="Pin the quality report that opens first in Datasets."
        >
          <form className="work-form" action={updateWorkspaceSettings}>
            <input type="hidden" name="operation" value="dataset" />
            <label>
              Preferred dataset
              <select name="import" defaultValue={datasetPreference.preferred_import_id ?? ""}>
                <option value="">None</option>
                {datasetPreference.preferred_import_id &&
                  !datasets.some(
                    (item) => item.dataset_id === datasetPreference.preferred_import_id,
                  ) && (
                    <option value={datasetPreference.preferred_import_id}>
                      Current pinned import
                    </option>
                  )}
                {datasets.map((item) => (
                  <option key={String(item.dataset_id)} value={String(item.dataset_id)}>
                    {label(item.dataset)} · {label(item.created_at)}
                  </option>
                ))}
              </select>
            </label>
            <button className="work-button">Save dataset preference</button>
          </form>
        </Panel>
      )}
      {billing && (
        <Panel title="Stripe test billing">
          <p>Test mode only. The benchmark remains free to explore.</p>
          <p>
            {billing.configured
              ? `Subscription status: ${billing.status}`
              : "Test billing is unavailable until Stripe test settings are configured."}
          </p>
          {billing.configured && (
            <form className="work-form" action={openTestBilling}>
              {!billing.subscription_entitlement && (
                <button className="work-button" name="page" value="checkout">
                  Open test checkout
                </button>
              )}
              {billing.portal_available && (
                <button className="work-button" name="page" value="portal">
                  Manage test subscription
                </button>
              )}
            </form>
          )}
        </Panel>
      )}
      <div id="activity">
        <Panel
          title="Background activity"
          description="Jobs visible to the current organization and role"
          action={
            !context.demo ? (
              <RefreshJobs
                active={rows.some((row) => row.status === "queued" || row.status === "running")}
              />
            ) : undefined
          }
        >
          <Table
            headers={["Job", "Kind", "Status", "Updated", "Details"]}
            rows={rows.map((row) => [
              row.id.slice(0, 12),
              row.kind,
              row.status,
              row.updated_at,
              <Link
                key="job"
                className="panel-link"
                href={`/workspace/settings?job=${row.id}#activity`}
              >
                View
              </Link>,
            ])}
            empty={
              context.demo
                ? "The public benchmark does not run private workspace jobs."
                : "There are no background jobs in this workspace."
            }
          />
          {selected && <Details record={selected} />}
        </Panel>
      </div>
    </>
  );
}
