import "server-only";

import { apiSettings } from "@/lib/api/client";
import type { components, paths } from "@/types/platform.generated";

type Schema = components["schemas"];
type WorkspaceContext = { accessToken: string; organizationId?: string };
type ReadContext = WorkspaceContext | { demo: true };
type Params<P extends keyof paths> = NonNullable<
  NonNullable<paths[P]["get"]>["parameters"]["query"]
>;
export type CustomerFilters = Params<"/api/v1/customers">;
export type RetentionDefaults = {
  budget: number;
  capacity: number;
  cost: number;
  effect: number;
  months: number;
  min_risk: number;
};
export type MapFilters = Params<"/api/v1/intelligence-map">;
type Analytics = Schema["SnapshotAnalytics"];
export type DriftCheck = {
  method: string;
  score: number | null;
  sample: number;
  reference_sample: number;
  status: string;
  review_threshold: number;
  missing_rate: number | null;
  reference_missing_rate: number;
  unseen_rate: number | null;
};
export type ModelMonitoring = {
  model_version: string | null;
  artifact_available: boolean;
  dataset_import: string | null;
  reference: string | null;
  reference_source_sha256: string | null;
  feature_sample_size: number;
  feature_sample_truncated: boolean;
  windows: { features: string; predictions: string };
  minimum_known_values: number;
  feature_drift: Record<string, DriftCheck>;
  prediction_drift: DriftCheck | null;
  prediction_sample_size: number;
  prediction_sample_truncated: boolean;
  risk_counts: Record<string, number>;
  inference_activity: {
    requests: number;
    attempted_rows: number;
    validation_failures: number;
    average_request_ms: number | null;
  };
  performance: string;
  demo_overlaps_reference: boolean;
};
type Query = Record<string, string | number | boolean | null | undefined>;
type AnalyticsView =
  | "overview"
  | "churn"
  | "risk-distribution"
  | "customer-value"
  | "contracts"
  | "service-adoption"
  | "segments"
  | "financial-exposure"
  | "risk-value-matrix"
  | "insights";
type RevenueView =
  | "overview"
  | "exposure"
  | "exposure-by-segment"
  | "exposure-by-risk"
  | "top-exposure-customers"
  | "concentration";

export class PlatformApiError extends Error {
  constructor(
    message: string,
    public readonly code: string,
    public readonly status?: number,
    public readonly requestId?: string | null,
    public readonly retryAfter?: string | null,
  ) {
    super(message);
    this.name = "PlatformApiError";
  }
}

function responseDetail(body: unknown): Schema["ErrorDetail"] | undefined {
  if (!body || typeof body !== "object" || !("error" in body)) return;
  const detail = body.error;
  if (
    detail &&
    typeof detail === "object" &&
    "code" in detail &&
    typeof detail.code === "string" &&
    "message" in detail &&
    typeof detail.message === "string" &&
    "request_id" in detail &&
    typeof detail.request_id === "string"
  ) {
    return { code: detail.code, message: detail.message, request_id: detail.request_id };
  }
}

export function platformClient(context: ReadContext, signal?: AbortSignal) {
  const demo = !("accessToken" in context);
  const ref = encodeURIComponent;
  async function request<T>(
    path: string,
    {
      query,
      body,
      idempotencyKey,
      binary,
      method = "GET",
      csv,
    }: {
      query?: Query;
      body?: unknown;
      idempotencyKey?: string;
      binary?: boolean;
      method?: "GET" | "POST" | "PATCH" | "DELETE";
      csv?: string;
    } = {},
  ): Promise<T> {
    const { baseUrl, timeout } = apiSettings();
    const url = new URL(`/api/v1${demo ? "/demo" : ""}${path}`, baseUrl);
    for (const [key, value] of Object.entries(query ?? {})) {
      if (value !== undefined && value !== null) url.searchParams.set(key, String(value));
    }
    const headers = new Headers({
      Accept: binary ? "text/csv, application/json, application/pdf" : "application/json",
    });
    if (!demo) {
      headers.set("Authorization", `Bearer ${context.accessToken}`);
      if (context.organizationId) headers.set("X-Organization-ID", context.organizationId);
    }
    if (body !== undefined || csv !== undefined) {
      headers.set("Content-Type", csv !== undefined ? "text/csv" : "application/json");
    }
    if (idempotencyKey) headers.set("Idempotency-Key", idempotencyKey);
    const deadline = AbortSignal.timeout(timeout);
    const requestSignal = signal ? AbortSignal.any([deadline, signal]) : deadline;
    try {
      const response = await fetch(url, {
        method,
        cache: "no-store",
        redirect: "error",
        signal: requestSignal,
        headers,
        body: csv ?? (body === undefined ? undefined : JSON.stringify(body)),
      });
      const requestId = response.headers.get("x-request-id");
      if (!response.ok) {
        const detail = responseDetail(await response.json().catch(() => undefined));
        throw new PlatformApiError(
          detail?.message ?? `The API returned HTTP ${response.status}.`,
          detail?.code ?? "http_error",
          response.status,
          requestId,
          response.headers.get("retry-after"),
        );
      }
      if (binary) return (await response.blob()) as T;
      if (response.status === 204) return undefined as T;
      try {
        return (await response.json()) as T;
      } catch (error) {
        if (requestSignal.aborted) throw error;
        throw new PlatformApiError(
          "The API returned unreadable JSON.",
          "invalid_response",
          response.status,
          requestId,
        );
      }
    } catch (error) {
      if (error instanceof PlatformApiError) throw error;
      if (deadline.aborted) throw new PlatformApiError("The API request timed out.", "timeout");
      if (signal?.aborted)
        throw new PlatformApiError("The API request was cancelled.", "cancelled");
      throw new PlatformApiError("The API could not be reached.", "unavailable");
    }
  }

  return {
    evaluation: (version: string) =>
      request<Record<string, unknown>>(`/models/${ref(version)}/metrics`),
    modelCard: (version: string) =>
      request<Record<string, unknown>>(`/models/${ref(version)}/card`),
    featureSchema: (version: string) =>
      request<Record<string, unknown>>(`/models/${ref(version)}/features`),
    monitoring: () => request<ModelMonitoring>("/models/current/monitoring"),
    globalExplanation: () =>
      request<Record<string, unknown>>("/models/current/explainability/global"),
    model: () => request<Schema["ModelMetadata"]>("/models/current"),
    customers: (query?: CustomerFilters) =>
      request<Schema["CustomerPage"]>("/customers", { query }),
    customer: (id: string) => request<Schema["Customer"]>(`/customers/${ref(id)}`),
    customer360: (id: string, explain = false) =>
      request<Schema["Customer360Response"]>(`/customers/${ref(id)}/360`, { query: { explain } }),
    predict: (body: Schema["Single"]) =>
      request<Schema["Prediction"]>("/predictions/single", { body, method: "POST" }),
    predictBatch: (body: Schema["Batch"], idempotencyKey?: string) =>
      request<Schema["Predictions"] | Schema["Job"]>("/predictions/batch", {
        body,
        idempotencyKey,
        method: "POST",
      }),
    workspaceOverview: (query?: CustomerFilters) =>
      request<
        Record<
          | "overview"
          | "contracts"
          | "segments"
          | "exposure-by-segment"
          | "risk-value-matrix"
          | "priority",
          Analytics
        >
      >("/analytics/workspace-overview", { query }),
    analytics: (view: AnalyticsView, query?: CustomerFilters) =>
      request<Analytics>(`/analytics/${view}`, { query }),
    segments: (query?: CustomerFilters) => request<Analytics>("/segments", { query }),
    map: (query?: MapFilters) => request<Schema["MapResult"]>("/intelligence-map", { query }),
    revenue: (view: RevenueView, query?: CustomerFilters) =>
      request<Analytics>(`/revenue/${view}`, { query }),
    retention: (query?: Params<"/api/v1/retention/priorities">) =>
      request<Analytics>("/retention/priorities", { query }),
    optimizeRetention: (body: Partial<Schema["Budget"]>) =>
      request<Analytics>("/retention/optimize", { body, method: "POST" }),
    simulate: (body: Schema["WhatIf"]) =>
      request<Schema["WhatIfResult"]>("/simulations/what-if", { body, method: "POST" }),
    ...(demo
      ? {}
      : {
          memberships: () =>
            request<{ organization_id: string; name: string; role: string }[]>(
              "/account/workspaces",
            ),
          createWorkspace: (name: string) =>
            request<{ organization_id: string }>("/account/workspaces", {
              method: "POST",
              body: { name },
            }),
          updateProfile: (name: string) =>
            request<{ display_name: string }>("/account/profile", {
              method: "PATCH",
              body: { name },
            }),
          renameWorkspace: (id: string, name: string) =>
            request<void>(`/account/workspaces/${ref(id)}`, { method: "PATCH", body: { name } }),
          members: (id: string) =>
            request<{ user_id: string; role: string; active: boolean }[]>(
              `/account/workspaces/${ref(id)}/members`,
            ),
          updateMember: (id: string, user: string, role: string, active: boolean) =>
            request<void>(`/account/workspaces/${ref(id)}/members/${ref(user)}`, {
              method: "PATCH",
              body: { role, active },
            }),
          inviteMember: (id: string, email: string, role: string) =>
            request<{ token: string; expires_at: string }>(
              `/account/workspaces/${ref(id)}/invitations`,
              { method: "POST", body: { email, role } },
            ),
          acceptInvitation: (token: string) =>
            request<{ organization_id: string }>("/account/invitations/accept", {
              method: "POST",
              body: { token },
            }),
          billingTestStatus: () =>
            request<{
              test_mode: boolean;
              configured: boolean;
              status: string;
              portal_available: boolean;
              subscription_entitlement: boolean;
            }>("/billing/test"),
          openTestBilling: (page: "checkout" | "portal") =>
            request<{ url: string }>(`/billing/test/${page}`, { method: "POST" }),
          retentionDefaults: (id: string) =>
            request<RetentionDefaults>(`/account/workspaces/${ref(id)}/retention-defaults`),
          saveRetentionDefaults: (id: string, body: RetentionDefaults) =>
            request<void>(`/account/workspaces/${ref(id)}/retention-defaults`, {
              method: "PATCH",
              body,
            }),
          updatePrivacy: (allowed: boolean) =>
            request<void>("/account/privacy", {
              method: "PATCH",
              body: { allow_copilot_history: allowed },
            }),
          datasetPreference: (id: string) =>
            request<{ preferred_import_id: string | null }>(
              `/account/workspaces/${ref(id)}/dataset-preference`,
            ),
          saveDatasetPreference: (id: string, preferred_import_id: string | null) =>
            request<void>(`/account/workspaces/${ref(id)}/dataset-preference`, {
              method: "PATCH",
              body: { preferred_import_id },
            }),
          membership: () =>
            request<{
              organization_id: string;
              name: string;
              role: string;
              display_name: string | null;
              allow_copilot_history: boolean;
            }>("/me"),
          datasets: () => request<Record<string, unknown>[]>("/datasets"),
          datasetQuality: (id: string) =>
            request<Record<string, unknown>>(`/datasets/${ref(id)}/quality`),
          scoreCustomer: (id: string, explain: boolean, idempotencyKey: string) =>
            request<Schema["Prediction"]>(`/customers/${ref(id)}/predict`, {
              method: "POST",
              query: { explain },
              idempotencyKey,
            }),
          history: (id: string) =>
            request<Schema["Prediction"][]>(`/customers/${ref(id)}/predictions`),
          createCustomer: (body: Schema["CustomerCreate"]) =>
            request<Schema["Customer"]>("/customers", { body, method: "POST" }),
          editCustomer: (id: string, body: Schema["Features"]) =>
            request<Schema["Customer"]>(`/customers/${ref(id)}`, { body, method: "PATCH" }),
          archiveCustomer: (id: string) =>
            request<void>(`/customers/${ref(id)}`, { method: "DELETE" }),
          validateDataset: (csv: string) =>
            request<Record<string, unknown>>("/datasets/validate", { csv, method: "POST" }),
          importDataset: (csv: string, idempotencyKey: string) =>
            request<Schema["Job"]>("/datasets/import", { csv, idempotencyKey, method: "POST" }),
          reports: (query?: Params<"/api/v1/reports">) =>
            request<Schema["ReportRecord"][]>("/reports", { query }),
          generateReport: (body: Schema["FileReport"], idempotencyKey: string) =>
            request<Schema["Job"]>("/reports/generate", { body, idempotencyKey, method: "POST" }),
          downloadReport: (id: string) =>
            request<Blob>(`/reports/${ref(id)}/download`, { binary: true }),
          jobs: (query?: Params<"/api/v1/jobs">) => request<Schema["Job"][]>("/jobs", { query }),
          job: (id: string) => request<Schema["Job"]>(`/jobs/${ref(id)}`),
          cancelJob: (id: string) =>
            request<Schema["Job"]>(`/jobs/${ref(id)}/cancel`, { method: "POST" }),
        }),
  };
}
