import type { ModelMonitoring } from "@/lib/api/platform";
import { CompareChart } from "./charts";
import { chart, distribution } from "./overview";
import { numeric, pct, Panel, Table } from "./primitives";

export function MonitoringPanels({ monitoring }: { monitoring: ModelMonitoring }) {
  const fields = Object.entries(monitoring.feature_drift);
  const scores = chart(distribution(monitoring.risk_counts), "amount");
  return (
    <>
      <Panel title="Model monitoring" description={monitoring.windows.features}>
        <p>
          Artifact {monitoring.artifact_available ? "verified at startup" : "unavailable"} · Model{" "}
          {monitoring.model_version ?? "unavailable"}
        </p>
        <p>
          Dataset import {monitoring.dataset_import ?? "unavailable"} · Feature sample{" "}
          {numeric(monitoring.feature_sample_size)}
          {monitoring.feature_sample_truncated ? " (capped)" : ""}
        </p>
        {monitoring.reference ? (
          <p>
            Reference: frozen training partition · source fingerprint{" "}
            {monitoring.reference_source_sha256}
          </p>
        ) : (
          <p>No compatible drift reference is available.</p>
        )}
        {monitoring.demo_overlaps_reference && (
          <p>
            The demo sample overlaps the training reference. Its comparison illustrates the method.
          </p>
        )}
        {fields.length > 0 && (
          <Table
            headers={[
              "Feature",
              "Method",
              "Value",
              "Review threshold",
              "Missing",
              "Unseen",
              "Status",
            ]}
            rows={fields.map(([name, row]) => [
              name.replaceAll("_", " "),
              row.method,
              numeric(row.score),
              numeric(row.review_threshold),
              pct(row.missing_rate),
              pct(row.unseen_rate),
              row.status.replaceAll("_", " "),
            ])}
          />
        )}
        <p>
          Each comparison needs {monitoring.minimum_known_values} known values in both cohorts. A
          threshold crossing calls for review.
        </p>
      </Panel>
      <div className="work-two">
        <Panel title="Prediction distribution" description={monitoring.windows.predictions}>
          {scores.length > 0 ? (
            <CompareChart data={scores} legend="Predictions" />
          ) : (
            <p>No saved predictions in this window.</p>
          )}
          <p>
            {numeric(monitoring.prediction_sample_size)} scores
            {monitoring.prediction_sample_truncated ? " (capped)" : ""}
          </p>
          <p>
            Score drift:{" "}
            {monitoring.prediction_drift?.score == null
              ? "insufficient data or reference"
              : numeric(monitoring.prediction_drift.score)}
          </p>
        </Panel>
        <Panel title="Inference activity" description="Measured in the current API process">
          <p>
            Requests {numeric(monitoring.inference_activity.requests)} · Attempted rows{" "}
            {numeric(monitoring.inference_activity.attempted_rows)}
          </p>
          <p>
            Validation failures {numeric(monitoring.inference_activity.validation_failures)} · Mean
            request {numeric(monitoring.inference_activity.average_request_ms)} ms
          </p>
          <p>Live performance is unavailable without matured, prospective outcomes.</p>
        </Panel>
      </div>
    </>
  );
}
