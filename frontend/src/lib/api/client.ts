import "server-only";

import type { AppEnvironment, HealthCheck, HealthResponse } from "@/types/api";

type ApiErrorCode = "configuration" | "timeout" | "unavailable" | "http_error" | "invalid_response";

export class ApiError extends Error {
  constructor(
    public readonly code: ApiErrorCode,
    message: string,
    public readonly status?: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export function apiSettings() {
  const rawUrl = process.env.BACKEND_API_URL ?? "http://127.0.0.1:8002";
  const baseUrl = URL.parse(rawUrl);
  const timeout = Number(process.env.BACKEND_REQUEST_TIMEOUT_MS ?? "3000");

  if (
    !baseUrl ||
    !["http:", "https:"].includes(baseUrl.protocol) ||
    baseUrl.username ||
    baseUrl.password ||
    baseUrl.pathname !== "/" ||
    baseUrl.search ||
    baseUrl.hash ||
    !Number.isInteger(timeout) ||
    timeout < 100 ||
    timeout > 30_000
  ) {
    throw new ApiError(
      "configuration",
      "Check the API origin and timeout in the server environment.",
    );
  }

  return { baseUrl, timeout };
}

async function request<T>(
  path: string,
  isResponse: (value: unknown) => value is T,
): Promise<{ data: T; requestId: string | null }> {
  const { baseUrl, timeout } = apiSettings();
  const signal = AbortSignal.timeout(timeout);

  try {
    const response = await fetch(new URL(path, baseUrl), {
      cache: "no-store",
      redirect: "error",
      signal,
      headers: { Accept: "application/json" },
    });

    if (!response.ok) {
      throw new ApiError(
        "http_error",
        `The API returned HTTP ${response.status}.`,
        response.status,
      );
    }
    const data: unknown = await response.json().catch((error: unknown) => {
      if (signal.aborted) throw error;
      throw new ApiError("invalid_response", "The API returned unreadable JSON.");
    });
    if (!isResponse(data)) {
      throw new ApiError(
        "invalid_response",
        "The API response did not match the expected contract.",
      );
    }
    return { data, requestId: response.headers.get("x-request-id") };
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (signal.aborted) throw new ApiError("timeout", "The health request timed out.");
    throw new ApiError(
      "unavailable",
      "The API could not be reached. Check that FastAPI is running.",
    );
  }
}

const environments: readonly AppEnvironment[] = ["development", "test", "staging", "production"];

function isHealthResponse(value: unknown): value is HealthResponse {
  if (value === null || typeof value !== "object") return false;
  return (
    "status" in value &&
    value.status === "ok" &&
    "service" in value &&
    value.service === "retainiq-api" &&
    "environment" in value &&
    environments.some((environment) => environment === value.environment)
  );
}

export function checkHealth(): Promise<HealthCheck> {
  return request("/api/v1/health", isHealthResponse);
}
