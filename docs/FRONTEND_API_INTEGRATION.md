# Next.js API integration

`frontend/src/lib/api/client.ts` holds the shared server-only API origin configuration and retains the existing health check. `platform.ts` adds a server-only client for private and demo operations. It forwards a server-obtained bearer token and selected organization for private requests, uses `AbortSignal.any` to combine caller cancellation and timeout, disables caching for tenant responses and captures safe API errors with request IDs. Browser UI should use server actions or route handlers that establish the logged-in user's session.

```typescript
const client = platformClient({ accessToken, organizationId }, signal);
const page = await client.customers({ limit: 25, sort: "risk", desc: true });
const profile = await client.customer360(page.items[0].customer_ref);
```

The existing server timeout defaults to 3,000 ms. On a local server rendering the full map, set `BACKEND_REQUEST_TIMEOUT_MS=8000` to accommodate the measured warm tail. Generated contracts describe wire structures. The client checks error shape and JSON readability, while Pydantic validates the server output. Dataset stage results and analytics groups have family-specific dynamic fields. Use the endpoint and provenance metadata to interpret them. Render an empty state for zero rows and retry 429/503 using a bounded backoff. Do not blindly retry a write without preserving its idempotency key.

```powershell
$env:PYTHONPATH = 'backend'
uv run --project backend --locked python scripts/export_openapi.py
Set-Location frontend
npm.cmd exec --yes --package=openapi-typescript@7.10.1 -- openapi-typescript ../docs/openapi-v1.json -o src/types/platform.generated.ts
npm.cmd exec -- prettier --write src/types/platform.generated.ts
npm.cmd run typecheck
```
