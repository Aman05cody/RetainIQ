# Phase 7 frontend architecture

```mermaid
flowchart LR
  B[Browser] --> M[Next.js marketing routes]
  M --> L[Server-rendered editorial layout]
  M --> H[Deferred hero scene]
  M --> I[Interactive showcase]
  I --> R[Same-origin public route handler]
  R --> A[Typed FastAPI demo client]
  A --> P[Isolated public benchmark]
```

`app/(marketing)` owns the homepage, platform, intelligence, use cases, pricing, resources, demo and sign-in availability. The Phase 1 health screen remains in `app/(development)/diagnostics`. Page files and editorial content are server components. Components with event handlers, observers, tabs or rendering loops use explicit client boundaries. The canvas scene loads through `next/dynamic` with server rendering disabled.

`app/api/public/preview/[view]/route.ts` allowlists a fixed collection of views. `lib/api/public-preview.ts` normalizes the generated Phase 6 DTOs and checks the demo flags, response shapes and finite numeric values. The UI receives a discriminated union in `lib/preview.ts`. API origins stay server-side. Browser request closure aborts the upstream request. Section intersection defers chart requests. Data errors and empty results remain different states.

The BFF uses GET for browser-triggered reads and non-mutating calculations. FastAPI still receives the existing POST scoring and optimization requests. Input ranges and model options are bounded before calling it. The benchmark client calls only `/api/v1/demo` and ignores caller authorization headers. Data requests use `no-store`. Workbook and workspace writes stay outside the public route family.

Exercise. Add a field to the normalized profile contract. Follow the compiler errors from the union to the data adapter and presentation. Read [the typed Phase 6 client](FRONTEND_API_INTEGRATION.md) for timeout configuration.
