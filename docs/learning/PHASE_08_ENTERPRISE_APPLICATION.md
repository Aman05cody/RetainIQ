# Phase 8 enterprise application

## Data and authorization

The route group under `frontend/src/app/(enterprise)` serves the benchmark separately from private workspaces. The command palette and sidebar share valid routes. Server components fetch typed data using `platformClient`. The backend origin, organization ID, and bearer session are resolved by `frontend/src/lib/workspace/scope.ts`. FastAPI rechecks current membership and applies PostgreSQL RLS on each operation. Server-rendered API requests use `no-store`, so a shared Next.js cache does not retain private data across users.

```mermaid
flowchart LR
    U[Browser] --> N[Next.js server page or action]
    N --> C[Request scope and typed client]
    C --> D[FastAPI public benchmark]
    C --> P[FastAPI authenticated workspace]
    P --> R[PostgreSQL RLS]
```

Use the same Supabase origin in the frontend server and FastAPI. Set `SUPABASE_PUBLISHABLE_KEY` on the frontend server and prepare an active membership through an authorized operator. The login action checks membership before setting HTTP-only cookies. Sessions expire and require sign-in again. Workspace switching verifies the new membership before changing the organization cookie.

## Dashboard and customer analysis

The overview uses the actual cohort selected by URL filters. It displays cross-sectional risk, contract churn and exposure rather than a historical series. `components/workspace/customers.tsx` keeps paging and filters on the server. Stable source references connect the table, model scoring and Customer 360. The private customer editor and report workflows call typed server actions. Dataset quality is reported by the existing ETL and worker.

SHAP values add to a raw model output around its baseline. Grouping and ordering change how a waterfall reads, while the final sum stays the same. The calibrated customer propensity is displayed separately. Exposure multiplies propensity by recorded monthly charge in source units and does not carry a verified future horizon.

## Exercise and interview questions

- Compare two contract filters and trace the query parameters into FastAPI. Explain the denominator used for observed churn.
- Open Customer 360 and trace the distinction between a saved prediction and an explanation generated for the current profile.
- Why use server rather than browser storage for the bearer token? An HTTP-only cookie blocks normal JavaScript access and allows the server to authenticate every scoped data request.
- Why shouldn't a demo selection make a private mutation? The demo route and server actor are independent of the private workspace, and authenticated backend mutations require current membership and role checks.

See [progress and verification](../PHASE_08_PROGRESS.md) and [the Phase 6 startup guide](PHASE_06_BACKEND_ENGINEERING.md).

## PCA map and scenarios

`frontend/src/components/workspace/intelligence.tsx` validates the numeric coordinates returned by FastAPI and retains one scale across axes. `map-view.tsx` renders SVG, a table, and stable customer selection. `map-scene.tsx` sends typed position, color and size buffers to one GPU points object. R3F renders on demand and Drei provides orbit controls. Segment centroids are separate markers. Reported distances are in the stored projection. The first three principal components preserve only part of the total fitted variance. A point coordinate is the dot product of its centered, transformed feature vector with the fitted component vector. Explained variance is the share of total fitted variance carried by that component. See the feature transformation and PCA fit in `analytics/bi/segmentation.py`.

`frontend/src/lib/workspace/actions.ts` sends supported hypothetical feature changes or bounded planning inputs to the existing services. The original record remains intact. Retention scenarios report assumed incremental financial value, costs, utilization and modeled ROI in source units. The optional sensitivity run reevaluates effectiveness at up to three levels with the other inputs held constant. For each eligible record, `analytics/bi/business.py` multiplies its exposure proxy by assumed effectiveness and a discount factor. That factor is margin times the sum, across assumed months, of survival to the start of the month divided by the cumulative discount factor. With a common contact cost, sorting positive-net candidates by modeled benefit and taking at most the lesser of team capacity and affordable contacts maximizes this scenario objective. Heterogeneous costs require a different optimization method.

- Open a sample in Customer 360 from the map. Explain why a short projected distance cannot establish similarity along omitted components.
- Vary capacity with budget and contact cost held constant. Compare the selected count with the financial and operational limits.
- Why can SHAP change when contract type changes? The model responds to an edited feature record. A causal estimate would require an intervention design and assumptions about confounding.

## Copilot tool dispatch and the provider boundary

The Copilot is a server-mediated analytics feature. Its Node route is `frontend/src/app/api/workspace-copilot/[scope]/route.ts`. It accepts a same-origin POST with a 4 KiB JSON envelope. The question has a 600-character limit. `scope.ts` authenticates the current organization through FastAPI before dispatching the question through `copilot-contract.ts`. Customer arguments must match the public benchmark reference format or the private UUID format for the active scope. Scenarios require explicit budget, integer capacity, contact cost and effectiveness percentage. Unsupported requests return an unavailable state. There is no SQL generator or database connection in the Copilot. Tools reuse the same typed services and parameterized, RLS-protected queries as the dashboard.

```mermaid
flowchart LR
    Q[Question and optional page context] --> S[Verify scope and select an allowlisted tool]
    S --> A[Fetch scoped FastAPI evidence]
    A --> E[Build facts and source links in RetainIQ]
    E -- Static topic and section headings --> G[Groq]
    G -- Bounded JSON indices --> V[Validate the ordering]
    E --> V
    V --> B[Render structured answer]
```

`copilot-evidence.ts` builds all figures, interpretation templates, source links, and provenance from a bounded set of read or compute tools. The current tool set covers snapshot KPIs, observed churn and cohort comparisons, modeled risk, high-value review, financial exposure, model evaluation, global and local SHAP, budget scenarios and dataset coverage. Missing denominators or values are handled as unavailable. The budget service already applies cost precision, eligibility, profitability, budget and capacity checks.

`copilot-provider.ts` sends only predefined topic and section labels to Groq. Provider output is limited to a short JSON object containing distinct, in-range section indices. RetainIQ draws the charts, fills the numbers and links the sources. Raw prompts, tenant identifiers, customer records, SQL, model versions, and numeric outputs stay in RetainIQ. The transport has a six-second deadline per attempt, with one retry on transport failures or 5xx responses, a token limit, and an in-process throttle. A multi-instance deployment needs a shared throttle or a gateway limit. Review your provider agreement for handling even these limited requests. The current completion requires validated structured JSON before the UI displays it. The Stop control aborts the browser request and signals the provider transport, while upstream analytical requests can still run to their own deadlines.

`copilot.tsx` displays evidence as numeric lists and bars. React renders text directly, with links limited to the active route prefix. The demo keeps tab-scoped evidence and uses canonical tool titles for saved questions. In the private workspace, the tab stores only approved aggregate answers with canonical tool titles, encrypted using a session-specific key derived on the server after membership verification. Private customer explanations, named review lists, failed questions and free-form private prompts are kept in the active page. History works on refresh within the same authenticated tab. It does not synchronize across devices or survive a new sign-in. This stores no provider or Supabase credentials in the history records.

## Phase 8 setup and tests in Windows PowerShell

Complete the [Phase 6 backend setup](PHASE_06_BACKEND_ENGINEERING.md) to restore the frozen dataset, model, segmentation run and local PostgreSQL roles. With the database DSNs and artifact versions from that setup loaded, start FastAPI from the RetainIQ root.

```powershell
$env:PYTHONPATH = "$(Get-Location);$((Resolve-Path backend).Path)"
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
uv run --project backend --locked --group data --group analysis --group modeling python -m uvicorn retainiq.main:create_app --factory --host 127.0.0.1 --port 8002 --no-access-log
```

Leave the API running at port 8002. From the RetainIQ root in a second terminal, use Node 24.

```powershell
Set-Location frontend
npm.cmd ci
$env:BACKEND_API_URL = 'http://127.0.0.1:8002'
$env:BACKEND_REQUEST_TIMEOUT_MS = '24000'
npm.cmd run build
npm.cmd run start -- --hostname 127.0.0.1
```

Open `http://127.0.0.1:3000/dashboard`. Configure `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` as frontend server variables for private sign-in, and the same `SUPABASE_URL` on FastAPI. The provider must have a real user with an active organization membership. For Copilot, inject `GROQ_API_KEY` into the frontend server process from your secret store, optionally set `GROQ_MODEL`, and restart the server. Both integrations are optional for the public benchmark. The key belongs in a server variable with no `NEXT_PUBLIC_` prefix. On a network that requires an HTTPS proxy, set `NODE_USE_ENV_PROXY=1` on the Node 24 frontend process before starting it. Preserve the environment’s proxy configuration and its `NO_PROXY` exceptions for the internal FastAPI address. A direct connection is the default elsewhere.

```powershell
# From frontend, in a separate terminal while both services run.
npx.cmd playwright install chromium
$env:PLAYWRIGHT_BASE_URL = 'http://127.0.0.1:3000'
$env:PLAYWRIGHT_LIVE_DEMO = '1'
$env:RETAINIQ_COPILOT_EVIDENCE_URL = 'http://127.0.0.1:8002/api/v1/demo/'
# Use this flag only if the running frontend has no Groq key.
$env:PLAYWRIGHT_NO_GROQ = '1'
npm.cmd run test:copilot
npx.cmd playwright test e2e/phase-08.spec.ts --workers=1
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run format:check
```

The Copilot evaluation injects a transport for provider response validation. Its optional live evidence check compares the rendered data to real benchmark denominators, scenario spend and exposure. To validate provider access with a configured account, open Copilot and submit a supported question. Inspect the displayed evidence and source. A transport fixture does not verify a Groq account or available model.

- Trace how observed churn is calculated and compare the group denominator on the dashboard with the Copilot evidence.
- What can an injected provider response change? Explain why the schema validates section indices and why calculations happen before the transport boundary.
- Why split tenant checks, text interpretation and provider integration? Trace a request attempting to use a private UUID from the demo.
- Compare the selected contacts when budget or capacity is binding. Explain why the result depends on the effectiveness assumption.
- Add a new analytics tool for a metric already present in FastAPI. Define its scope, argument bounds, evidence labels and availability behavior before exposing the prompt.
