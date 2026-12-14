export type AppEnvironment = "development" | "test" | "staging" | "production";

export interface HealthResponse {
  status: "ok";
  service: "retainiq-api";
  environment: AppEnvironment;
}

export interface HealthCheck {
  data: HealthResponse;
  requestId: string | null;
}
