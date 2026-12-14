import { Activity, CircleAlert, LoaderCircle } from "lucide-react";

import { ApiError, checkHealth } from "@/lib/api/client";
import type { HealthCheck } from "@/types/api";

export function HealthLoading() {
  return (
    <div
      role="status"
      className="flex min-h-36 items-center gap-3 p-5 text-sm text-muted-foreground sm:p-7"
    >
      <LoaderCircle aria-hidden="true" className="size-4 motion-safe:animate-spin" />
      Checking API connection…
    </div>
  );
}

export async function HealthPanel() {
  let result: HealthCheck;
  try {
    result = await checkHealth();
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    return (
      <div role="status" className="min-h-36 p-5 sm:p-7">
        <p className="flex items-center gap-2 font-medium text-warning">
          <CircleAlert aria-hidden="true" className="size-4" /> API unavailable
        </p>
        <p className="mt-2 text-sm text-muted-foreground">{error.message}</p>
      </div>
    );
  }

  return (
    <div className="p-5 sm:p-7">
      <p role="status" className="flex items-center gap-2 font-medium text-success">
        <Activity aria-hidden="true" className="size-4" /> API reachable
      </p>
      <pre
        aria-label="API health response"
        className="mt-4 overflow-x-auto rounded-md border border-border bg-muted p-4 font-mono text-xs leading-6 sm:text-sm"
      >
        {JSON.stringify(result.data, null, 2)}
      </pre>
      {result.requestId && (
        <p className="mt-3 break-all text-xs text-muted-foreground">
          Request ID <span className="font-mono">{result.requestId}</span>
        </p>
      )}
    </div>
  );
}
