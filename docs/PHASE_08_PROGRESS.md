# Phase 8 progress

## 8A · Enterprise dashboard

Implemented the enterprise shell, executive analytics, customer management, model scoring, segments, revenue, ingestion, reporting and settings using the existing API. Public benchmark workflows and private route denial are verified.

## 8B · Interactive intelligence

Verified the fitted PCA map, reduced-motion alternative, What-If Simulator and Retention Studio against the benchmark and existing model.

## 8C · Analytics Copilot

Implemented and verified scoped Copilot tools against real benchmark results. The Groq transport and failure paths are covered by contract tests. Live Groq access requires server credentials.

### 8A checkpoint work in progress

Implemented the shared enterprise shell and scoped routes under `/dashboard` and `/workspace`, a configured Supabase sign-in route, and overview, customer directory, Customer 360, predictions, segments, revenue, datasets, model intelligence, reports and settings. Main code is in `frontend/src/components/workspace/`, `frontend/src/lib/workspace/` and `frontend/src/app/(enterprise)/`.

The frozen model metrics are served through additive keys on the existing endpoint. The new dashboard aggregate returned 7,043 customers and one common import ID across six panels in a measured 2.37-second local request. This removes repeated database queries for an executive view. The earlier dashboard build and 50 backend regressions passed. Final bundled browser checks are pending. Actual hosted credentials are unavailable for live private sign-in verification.

**Next step:** finish the bundled production build and Chromium dashboard checkpoint, then implement 8B under the same workspace shell.

### 8A checkpoint result

The bundled production build started and the Phase 8 Chromium dashboard suite reported passed with no failed tests. The suite exercised unauthenticated workspace redirect, read-only demo, executive metrics, customer risk filter, Customer 360, single model scoring, page navigation and the mobile sidebar. The standalone API returned one common dataset across all six overview panels. Private hosted sign-in and UI uploads remain unverified. The Phase 6 backend suite exercised authenticated operations against disposable PostgreSQL and passed 50 tests. Dashboard screenshot capture remains pending. Begin 8B using the existing PCA, what-if and budget endpoints.

### 8B checkpoint work in progress

Added `/map`, `/simulator`, and `/retention` under both dashboard scopes. The map has a keyboard-selectable SVG/table alternative, shared-scale PCA coordinates, point and centroid metadata, color modes, camera controls and explicit 3D activation. What-if and budget operations use the existing backend and submit immutable scenarios. The live PCA response verified 7,043 eligible records and variance of 57.74%, 24.28%, and 7.53%. The budget endpoint returned five selected customers at 60 source units for an 80-unit budget and a contact capacity of five. Browser verification of the current build is pending.

**Next step:** pass 8B browser and build checks, then add provider-gated, grounded analytics.

### 8B checkpoint result

The production build and both targeted Chromium tests passed. They exercised selection on the real PCA plot, Customer 360 navigation, what-if scoring, the constrained retention form, and reduced-motion access to the data table. A separate Chromium SwiftShader session rendered the 3D canvas, exercised camera drag and reset, and captured the map at desktop and mobile widths. A hydration timing regression reproduced before the fix, then passed with the selector enabled after hydration. Screenshots and browser timings are in `docs/assets/phase-08/`. Phase 8C may proceed.

### 8C checkpoint

The full Copilot interface is available under both scopes. The route rechecks current membership for a private request, accepts only same-origin bounded JSON, and dispatches to known typed API tools. Groq receives static section headings and a topic code. Results are rendered from RetainIQ's own structured evidence and links. The application enforces provider output validation, request deadlines, bounded retries and a per-process rate limit. Tab history uses canonical titles. Private aggregate history is encrypted and scoped to the authenticated session.

Six Copilot checks passed, including live reconciliation of segment denominators, high-risk exposure and retention spend, plus mocked provider failure, output validation and private-data minimization. A Chromium checkpoint passed six workflow tests, including private-route denial, the public Copilot unavailable state, direct 403 and 422 requests, analytics navigation, the 2D map alternative, the what-if form and retention capacity. A supported question returned HTTP 503 with the expected configuration message in this environment, where no Groq API key is available. Hosted Supabase sign-in is unverified. The post-review build and the new prediction CSV browser check are in progress.

The running build, captures and expanded verification are recorded below.

### Verification after visual review

- The final optimized frontend build, TypeScript check and initial formatting and ESLint checks passed. The latest PostgreSQL-backed Pytest suite passed all 50 checks, with two existing Seaborn warnings. The running frontend diagnostics matched the live ready FastAPI service.
- The expanded Chromium run passed six tests, including scoring a benchmark customer from CSV and exporting the resulting propensity and model provenance. One covering the revenue link reached its 15-second heading deadline while the backend regression suite was also running. Revenue rendered successfully in the subsequent capture. The targeted rerun checked the exact page heading with a timeout aligned to the backend request window and passed, as did the Phase 7 homepage navigation smoke test. All seven Phase 8 workflows passed across the captured run and targeted rerun.
- The final capture wrote 12 desktop and mobile images under `docs/assets/phase-08/`. In Chromium 156, one browser capture measured 11.91 seconds to the executive heading, 6.33 seconds to revenue, 5.88 seconds to the PCA map, and 0.79 seconds to the Copilot shell with the provider disabled. These are local observations. `dashboard-timings.json` includes the other routes. The shared-snapshot API was measured separately at 2.37 seconds. Field performance and an integrated hardware GPU remain unverified.

### Release handoff

A separate browser run used the production frontend, real FastAPI handlers, a disposable PostgreSQL database and locally signed test JWTs. An owner created a customer and opened Customer 360. The owner validated a clearly synthetic test CSV, queued import, and opened its persisted quality report after the worker completed. The viewer did not have an upload action. A user from another organization was denied. The synthetic fixture was isolated from the benchmark. This check exercised private browser workflows without hosted Supabase sign-in.

Hosted Supabase sign-in, a real Groq completion and physical integrated graphics remain unverified. Copilot provides tab-scoped history and a validated evidence response. The CSV importer follows the backend's supported ordered header. The Phase 8 implementation can enter Phase 9 release verification when authorized. Keep dashboard latency and hosted integrations in the release checks.
