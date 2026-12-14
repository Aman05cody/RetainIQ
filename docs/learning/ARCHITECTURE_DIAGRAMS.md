# RetainIQ architecture diagrams

These diagrams show implemented boundaries and data flows. The final diagram also shows the documented target for future hosted deployment.

## 1 · System architecture

```mermaid
flowchart LR
  Browser --> Next["Next.js pages and server routes"]
  Next --> API["FastAPI"]
  Next --> Auth["Supabase Auth"]
  Next --> Groq["Optional Groq evidence ordering"]
  API --> PG["PostgreSQL"]
  API --> ML["Versioned inference and segmentation"]
  PG --> Worker["Import, score and report worker"]
  PG --> BI["Governed benchmark exports"]
  API <-->|Test checkout and signed events| Stripe["Stripe test mode"]
```

[Architecture overview](../../ARCHITECTURE.md) · [Service factory](../../backend/retainiq/main.py)

## 2 · Core relational tables

```mermaid
erDiagram
  ORGANIZATIONS ||--o{ ORGANIZATION_MEMBERSHIPS : contains
  USER_PROFILES ||--o{ ORGANIZATION_MEMBERSHIPS : belongs
  ORGANIZATIONS ||--o{ CUSTOMERS : owns
  ORGANIZATIONS ||--o{ DATASET_IMPORTS : owns
  CUSTOMERS ||--o{ CUSTOMER_FEATURE_SNAPSHOTS : has
  DATASET_IMPORTS ||--o{ CUSTOMER_FEATURE_SNAPSHOTS : loads
  CUSTOMER_FEATURE_SNAPSHOTS ||--o| OBSERVED_CHURN_OUTCOMES : records
  CUSTOMERS ||--o{ API_PREDICTIONS : receives
  CUSTOMER_FEATURE_SNAPSHOTS o|--o{ API_PREDICTIONS : provides
  ORGANIZATIONS ||--o{ API_JOBS : queues
  USER_PROFILES ||--o{ API_JOBS : requests
  ORGANIZATIONS ||--o{ API_REPORTS : scopes
  USER_PROFILES ||--o{ API_REPORTS : requests
```

Private snapshot and customer relationships use composite tenant keys when applicable. API predictions can refer to current manual features without a snapshot. [Data foundation](../../supabase/migrations/20261212000100_data_foundation.sql) · [API jobs and reports migration](../../supabase/migrations/20261213000300_api_platform.sql)

## 3 · Benchmark ETL

```mermaid
flowchart LR
  A["Pinned source CSV"] --> D["Acquire and SHA-256 verify"]
  D --> V["Parse types and validate categories and keys"]
  V --> Q["Row and quality findings"]
  V --> C["Processed data and lineage manifest"]
  C --> B["COPY to temporary staging"]
  B --> P["Transactional load of import, customers and snapshots"]
  P --> E["Governed pseudonymous export"]
```

[ETL pipeline](../../backend/retainiq/data/pipeline.py) · [Database load and export](../../backend/retainiq/data/database.py)

## 4 · Supervised training

```mermaid
flowchart TB
  S["Verified source and disjoint split"] --> T["Train folds fit pipelines and search candidates"]
  S --> C["Calibration fit partition"]
  S --> V["Validation selects calibration, family and threshold"]
  S --> H["Final held-out partition"]
  T --> C --> V
  V --> F["Freeze winner and policy"]
  F --> E["One held-out evaluation"]
  H --> E
  E --> R["Bundle, manifest, evaluation and optional MLflow"]
```

[Training](../../ml/train.py) · [Leakage controls](../LEAKAGE_PREVENTION.md)

## 5 · Inference

```mermaid
flowchart LR
  I["Pydantic request"] --> S["Scope and feature validation"]
  B["Trusted version and checksum"] --> P["Frozen feature pipeline"]
  S --> P
  P --> E["Estimator and fitted calibration policy"]
  E --> R["Propensity, validation threshold and risk band"]
  R --> A["API response"]
  R --> D["Authorized durable prediction when requested"]
```

[Feature validation and scoring](../../ml/inference.py) · [Platform service](../../backend/retainiq/services/platform.py)

## 6 · Individual SHAP

```mermaid
flowchart LR
  X["Validated features"] --> P["Frozen feature transform"]
  P --> E["LinearExplainer or TreeExplainer"]
  B["Reference or tree path statistics"] --> E
  E --> G["Sum encoded contributions by business feature"]
  G --> C["Reconstruct and compare raw model output"]
  C --> O["Baseline, scale and sorted contributions"]
```

[Explanation engine](../../ml/explain.py) · [Explanation guide](../EXPLAINABLE_AI.md)

## 7 · Customer segmentation

```mermaid
flowchart LR
  R["Benchmark reference rows"] --> T["Weighted feature blocks"]
  T --> K["K-Means candidates"]
  T --> H["Hierarchical and DBSCAN comparison"]
  K --> G["Minimum size, stability and silhouette"]
  H --> M["Candidate diagnostics"]
  G --> F["Frozen K-Means and segment IDs"]
  F --> A["Assign segment to compatible customer"]
```

[Segmentation code](../../analytics/bi/segmentation.py) · [Clustering evaluation](../CLUSTERING_EVALUATION.md)

## 8 · PCA transformation

```mermaid
flowchart LR
  X["Transformed reference matrix"] --> C["Centering and full SVD"]
  C --> P["Saved directions, variance and center"]
  Y["New row"] --> T["Apply frozen feature blocks"]
  P --> Z["Project with saved center and directions"]
  T --> Z
  Z --> V["First three coordinates"]
  V --> Map["3D map and 2D fallback"]
```

Segment assignment uses the wider transformed matrix. [Projection function](../../analytics/bi/segmentation.py) · [PCA notes](../DIMENSIONALITY_REDUCTION.md)

## 9 · Financial exposure

```mermaid
flowchart LR
  A["Scoped observed charges"] --> J["Join on governed customer reference"]
  B["Scoped propensity and risk band"] --> J
  J --> E["Exposure proxy equals propensity times charge"]
  J --> U["Count coverage and missing values"]
  E --> G["Aggregate by segment, value or risk"]
  U --> R["Dashboard and reports"]
  G --> R
```

[Exposure calculations](../../analytics/bi/business.py) · [Exposure definitions](../REVENUE_RISK_INTELLIGENCE.md)

## 10 · Retention and simulation

```mermaid
flowchart LR
  A["Filtered customer scores"] --> B["Positive-net eligibility"]
  C["Explicit cost, effectiveness and horizon assumptions"] --> B
  B --> D["Rank value at common cost"]
  D --> E["Apply budget and capacity"]
  E --> F["Spend, scenario value, net and ROI"]
  X["Selected customer and proposed feature changes"] --> Y["Validate and score original plus modified rows"]
  Y --> Z["Show propensity difference and constraints"]
```

[Optimization](../../analytics/bi/business.py) · [Scenario service](../../backend/retainiq/services/platform.py)

## 11 · FastAPI request lifecycle

```mermaid
sequenceDiagram
  participant C as Client
  participant M as Request middleware
  participant A as Versioned route
  participant S as Scope dependency
  participant P as Scoped PostgreSQL
  C->>M: HTTP request
  M->>A: Request ID, host or origin checks and limits
  A->>S: Parse context and required role
  S->>P: Resolve membership in scoped transaction
  P-->>S: Role and visible data context
  S-->>A: Scope
  A->>P: Bound query or job enqueue
  A-->>M: Typed response or structured error
  M-->>C: Response and request ID
```

[App middleware](../../backend/retainiq/main.py) · [Scope dependency](../../backend/retainiq/dependencies/auth.py)

## 12 · Managed authentication

```mermaid
sequenceDiagram
  participant U as User browser
  participant N as Next.js server
  participant S as Supabase Auth
  participant A as FastAPI
  U->>N: Sign in or verified email callback
  N->>S: Exchange credentials or typed email token
  S-->>N: User access token or refusal
  N-->>U: HTTP-only session cookie, or retry state
  U->>N: Open private workspace
  N->>A: Bearer access token and selected workspace
  A->>S: Resolve signing keys when required
  A-->>N: Authorized result or expired-session response
```

[Frontend authentication](../../frontend/src/lib/workspace/auth.ts) · [Backend verification](../../backend/retainiq/dependencies/auth.py)

## 13 · Multi-tenant authorization

```mermaid
flowchart LR
  T["Verified bearer subject"] --> O["Active organization membership"]
  K["Requested organization"] --> O
  O --> R["Route role permission"]
  R --> S["Transaction-local identity and restricted DB role"]
  S --> L["RLS over organization-scoped rows"]
  L --> D["Authorized data only"]
  B["Configured benchmark context"] --> Q["Explicit read-only demo rules"]
  Q --> P["Governed public responses"]
  O -->|Missing or revoked| N["Refuse request"]
```

[Authorization matrix](../API_AUTHORIZATION.md) · [Account functions](../../supabase/migrations/20261213000500_workspace_accounts.sql)

## 14 · Frontend component boundaries

```mermaid
flowchart LR
  L["Root theme and layout"] --> M["Marketing route group"]
  L --> S["Enterprise scope layout"]
  M --> H["Hero, editorial sections and showcase"]
  S --> W["Server workspace pages"]
  W --> C["Live authorized API client"]
  W --> V["Client charts, tables and interactions"]
  V --> G["Lazy WebGL map"]
  W --> O["Reports, settings and monitoring"]
```

[Frontend structure](../FRONTEND_ARCHITECTURE.md) · [Workspace components](../../frontend/src/components/workspace/)

## 15 · Three.js rendering

```mermaid
flowchart LR
  H["Procedural homepage continuum"] --> HS["Hero scene"]
  M["Authorized PCA points and controls"] --> B["Position, shade and size buffers"]
  B --> V["Vertex shader and clip coordinates"]
  V --> F["Fragment shader and point appearance"]
  F --> R["R3F canvas and orbit controls"]
  H --> HF["Static hero with reduced motion or unsupported WebGL"]
  R -->|Lost or unavailable context| Q["Accessible 2D and tabular view"]
```

[Hero fallbacks](../HERO_VISUALIZATION.md) · [Interactive map buffers and shaders](../../frontend/src/components/workspace/map-scene.tsx)

## 16 · Copilot tool routing

```mermaid
flowchart LR
  Q["Question and workspace scope"] --> T["Recognize supported local analytics topic"]
  T --> A["Call authorized fixed application API"]
  A --> F["Build grounded evidence"]
  F --> P["Optional provider receives section labels and topic"]
  P --> V["Validate bounded evidence indices"]
  V --> R["Display local evidence in selected order"]
  F --> R
```

[Evidence construction](../../frontend/src/lib/workspace/copilot-evidence.ts) · [Provider contract](../../frontend/src/lib/workspace/copilot-provider.ts)

## 17 · Model operations

```mermaid
flowchart TB
  T["Manual reproducible training"] --> C["Verified candidate bundle and tracking"]
  C --> R["Human review and validation guardrails"]
  R --> D["Explicit activation decision"]
  D --> P["Deployment model pin and readiness"]
  P --> I["Scoped scoring and monitoring"]
  S["Verified training reference"] --> I
  I --> H["Review drift, availability and live labels when mature"]
  H --> R
  D --> B["Reviewed rollback to a verified earlier version"]
```

[Lifecycle](../../ml/lifecycle.py) · [Drift](../../ml/drift.py) · [Monitoring API service](../../backend/retainiq/services/monitoring.py)

## 18 · Deployment target and verification

```mermaid
flowchart LR
  PR["GitHub Actions release checks"] --> Build["Locked Next.js and CPU backend builds"]
  Build --> N["Vercel frontend target"]
  Build --> A["CPU FastAPI and worker target"]
  N --> A
  N --> Auth["Managed Supabase Auth target"]
  A --> DB["Supabase PostgreSQL target"]
  A --> R["Read-only verified artifacts"]
  A --> B["Stripe test mode when configured"]
  N --> G["Optional Groq when configured"]
  A --> Probe["Readiness gate"]
```

Hosted targets require provider configuration and staging verification. [Deployment procedure](../DEPLOYMENT.md) · [Local Compose configuration](../../infrastructure/compose.yaml)
