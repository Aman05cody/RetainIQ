# RetainIQ

**AI Customer Intelligence & Retention Platform**  
*Customer Intelligence, Reimagined.*

Status: Phase 0 planning · 2026-12-12

## Product objective

Help subscription businesses decide which customers to contact, why those customers may churn, how much recurring revenue is exposed, and what the team should investigate next. The primary workflow goes from a portfolio view to a prioritized queue to a Customer 360 profile and an auditable retention action.

| User | Decision |
| --- | --- |
| Customer success lead | Allocate outreach capacity across accounts and assign follow-ups. |
| Account manager | Review an account’s history, risk drivers, and next action. |
| Revenue operations analyst | Reconcile revenue exposure, validate data freshness, and share reports. |
| Organization administrator | Control access, imports, integrations, and subscription settings. |
| Model operator | Compare candidate models, track data and performance changes, and roll back a model version. |

The initial scoring unit is a subscription customer account within one organization. The proposed first modeling contract is voluntary churn within 30 calendar days from a prediction timestamp, among accounts active at that timestamp. Confirm label semantics and achievable coverage on approved customer data before training. Record involuntary churn, reactivation, refunds, cancellations, and incomplete follow-up explicitly in the dataset contract. All live analytics come from authorized inputs, stored events, and computed outputs.

## Capabilities and acceptance criteria

| ID | Capability | Acceptance criterion |
| --- | --- | --- |
| F01 | Marketing website | Responsive, accessible public site explains the product with purposeful motion and working navigation. Product previews identify their data status, and published claims have evidence. |
| F02 | Authentication and workspaces | Supabase sign-in, invitation acceptance, organization creation, and workspace switching work end to end. Users can access only organizations where they hold active membership. |
| F03 | Business intelligence dashboard | KPI values reconcile with filtered records and show the time window, coverage, units, and freshness. Users can drill into contributing customers. |
| F04 | Customer management and Customer 360 | Users can search and filter accounts, review events and subscription history, and see model context and authorized retention activity in one account view. |
| F05 | Churn prediction | Eligible accounts receive versioned probabilities from an approved model. Missing prerequisites produce an explicit unavailable state. Historical predictions remain traceable. |
| F06 | Individual SHAP explanations | Each supported score links to ranked feature contributions, baseline, model version, and explanation scale. The view explains that model contributions describe associations. |
| F07 | Segmentation | Versioned clustering assigns eligible accounts to interpretable groups. Users can inspect segment distributions, sizes, and drill down to members. |
| F08 | 3D intelligence map | Users can explore a versioned segment projection, select an account, and open its profile. A keyboard-accessible table or 2D view supports equivalent account selection and filters. |
| F09 | Revenue at risk | Users can compare gross flagged MRR and probability-weighted exposure by cohort and currency. Every total has a documented denominator and an account-level reconciliation. |
| F10 | Retention prioritization | A versioned ranking policy exposes its inputs. Authorized users can assign follow-up work, record outcomes, and recover prior action history. |
| F11 | What-if simulator | Users can edit approved inputs, validate bounds, and compare scored baseline and hypothetical scenarios under the same model version. Scenarios are labeled as model sensitivity estimates. |
| F12 | CSV ingestion and batch predictions | Uploads produce a validation summary, explicit row errors, and a reproducible accepted batch. Batch scoring exposes job status, approved model version, and the associated results. |
| F13 | Analytics copilot | The Groq-backed copilot can answer supported questions using tenant-scoped analytics with cited query context and dates. It can surface missing evidence and handle provider errors. |
| F14 | Model monitoring and drift | Operators can inspect feature and score drift, input quality, prediction coverage, and delayed performance on matured labels. Monitoring shows sample size and reference window. |
| F15 | Downloadable reports | Users can export filtered tenant data as CSV and a shareable PDF snapshot with generation time, filters, units, and versions where relevant. |
| F16 | Team and role management | Owner, admin, analyst, and viewer permissions are enforced on the server. Invites, role changes, and removal are auditable. |
| F17 | Test-mode billing | Authorized members can exercise test checkout and the billing portal. Verified, idempotent test webhooks update test entitlement state, and billing screens identify the environment. |
| F18 | Power BI integration | An authorized operator can refresh a model from an organization’s governed reporting export. SQL views and DAX measures reconcile with the in-app report for the same scope. |

## Visual and interaction direction

Build an original editorial identity around ink surfaces, warm-white type, a restrained teal signal color, and a distinct amber risk state. Use cinematic headline scale on the public site and tabular numerals in the app. Compose product screens around a strong hierarchy, carefully aligned tables, dividers, and focused detail views. Reserve ambient light and dimensional graphics for intentional moments. Source imagery according to the brand and keep company marks, endorsements, and product outcome claims out of the public site until verified and approved.

The authenticated app uses a persistent workspace switcher and navigation for Overview, Customers, Segments, Retention, Imports, Models, Reports, and Settings. A copilot entry point carries the current workspace scope. The core analyst journey starts at Overview, drills into a cohort or queue, then opens Customer 360. Mobile layouts prioritize KPI context, readable tables, and account details.

Use motion to communicate state and spatial relationships. Honor reduced-motion preferences, preserve keyboard focus during transitions, and avoid requiring motion or color for meaning. Aim for WCAG 2.2 AA. Provide loading, empty, stale, partial-data, forbidden, and recoverable error states. Show a user-actionable reason when analytics, an export, or a prediction is unavailable.

## Data and commercial boundaries

- Use approved authorized inputs with recorded provenance and licensing. A public demo may use an approved public dataset with attribution and a clearly visible Demo label. Technical fixtures belong in tests. Show empty states until the relevant approved data is available.
- Revenue exposure is recurring revenue associated with potential churn. Expected sums use calibrated probabilities where suitable. Product claims about revenue saved require measured outcomes.
- Test-mode billing is the phase target. Proposed provider is Stripe test mode. Live collection, plan pricing, and production billing policy need a future phase decision.
- CSV is the first data ingress. Power BI begins with governed import and verified refresh. Additional sources, embedded Power BI licensing, and automated outbound interventions are future product decisions.
- Before production readiness, agree on data residency, PII retention and deletion, backup recovery targets, support expectations, representative load targets, and model promotion criteria. Record owners and evidence as these decisions are made.

See [Architecture](ARCHITECTURE.md), [Implementation roadmap](ROADMAP.md), and [Project instructions](AGENTS.md).
