# RetainIQ project handbook

RetainIQ teaches how to build a subscription analytics product from trustworthy source data to an authorized decision workflow. The benchmark lets a learner repeat calculations and inspect model behavior. In a private workspace, businesses can upload and inspect their own compatible data, score customers, apply filters, and generate reports. The product expresses its limits at each stage because an observed benchmark label, a modeled propensity and a hypothetical outcome are different quantities.

Use the [course](course/README.md) for 34 structured lessons, the [mathematics guide](MATHEMATICS.md) to reconstruct formulas, the [source walkthrough](SOURCE_WALKTHROUGH.md) to navigate implementations, and the [12-week plan](TWELVE_WEEK_PLAN.md) to schedule practice. The [diagram collection](ARCHITECTURE_DIAGRAMS.md) shows the boundaries in each subsystem.

## 1 · Follow one customer through the system

1. Start from the governed customer snapshot. ETL consumes a pinned source, parses types, validates IDs and domains, and checks coverage and provenance before a transactional database load.
2. A browser route in Next.js resolves public or private workspace context and calls the versioned FastAPI service. Public responses contain governed benchmark projections and pseudonymous customer references.
3. FastAPI validates identity and membership before a private query. A database role with RLS then constrains the visible rows for the requested organization. A worker claims authorized import and report jobs from PostgreSQL.
4. The prediction runtime loads the approved model with a trusted manifest and applies the frozen feature contract. It returns a propensity and risk band alongside model metadata, and an optional SHAP explanation of the raw score.
5. Data can flow to Customer 360, the map, retention planning and scoped reports. The authorized Power BI benchmark exporter has a separate build path and a defined data model.

Read the [service factory](../../backend/retainiq/main.py), [scoped requests](../../backend/retainiq/api/v1/routes.py), [workspace scope resolver](../../frontend/src/lib/workspace/scope.ts) and [data pipeline](../../backend/retainiq/data/pipeline.py).

## 2 · Data engineering, SQL and statistics

The IBM Telco benchmark includes one snapshot row per customer. It carries a publisher churn label and recorded charges. A cleaned row keeps feature semantics such as “No internet service” distinct from a missing value. Source identifiers are excluded from model inputs. Each private import is checked inside its organization and its findings are stored with the job.

Use the database dimensions and scoped views for grouping. For example, a left join to known labels retains customers absent from the label table. `COUNT(*)` then counts joined rows while `COUNT(observed_churn)` counts known values. Check the grain before each join. A repeated outcome or a one-to-many join can overcount customers and revenue. Parameterize date, ID, filter or limit values. Match tenant IDs in join keys where the tables are tenant-scoped.

The measured benchmark has 7,043 customers, 1,869 labeled churned and 5,174 labeled retained. Its churn share is `1869/7043 = 26.536987%`. This is a snapshot share. For an illustrative comparison, a group with 2 of 10 churned and one with 30 of 100 yield 32/110 overall, rather than an unweighted average of the group shares. EDA examines missingness, dispersion, service adoption and group differences. Hypothesis tests quantify compatibility with a null under assumptions. An effect size and confidence interval give magnitude and uncertainty. Neither a small p-value nor a large effect size establishes causality.

Follow the [dataset provenance](../DATASET_SELECTION.md), [ETL](../ETL_PIPELINE.md), [database schema](../DATABASE_SCHEMA.md), [portfolio SQL](../../analytics/sql/01_portfolio.sql), [EDA report](../EDA_REPORT.md) and [statistical analysis](../STATISTICAL_ANALYSIS.md).

## 3 · Training, evaluation and explainability

A supervised model estimates the probability of the benchmark label from a restricted list of input features. Candidate pipelines put imputers, one-hot encoding, scaling and feature derivation inside fitting folds. The split separates training, calibration, validation and a final held-out set. Training CV compares a dummy, logistic regression and tree-based candidates. The calibration set fits mappings, validation compares them and selects thresholds, and the final holdout measures the frozen decision. With real dated cohorts, split by time and exclude signals that become available after the scoring timestamp.

For logistic regression, `z = b + Σ wⱼxⱼ` and `p = 1/(1+exp(−z))`. The penalty reduces overly large coefficients. Validation selected raw probability over the fitted calibration candidates. The 1,409-row holdout for `4fd18808f1e672d0` measured ROC AUC 0.85220, average precision 0.66191, Brier 0.13394, ten-bin ECE 0.01920 and F1 0.6343. F1 depends on the selected threshold. AP summarizes precision gained across increasing recall, while Brier measures the squared error of the probabilities. Group differences and benchmark timing limit any transfer to a live cohort.

SHAP distributes a model output around a baseline. The implementation transforms the row with the frozen preprocessor, computes model-specific contributions, sums encoded columns into business features and checks additivity. This logistic model explains the uncalibrated log-odds. A change of +0.5 in log-odds corresponds to multiplying odds by about 1.65, with probability change depending on the starting point. Human readers should not treat a feature contribution as the measured effect of changing the service.

Read [training](../../ml/train.py), [preprocessing](../../ml/preprocessing.py), [calibration](../../ml/calibration.py), [SHAP](../../ml/explain.py), [the model card](../MODEL_CARD.md) and [holdout evaluation](../MODEL_EVALUATION.md).

## 4 · Segments, PCA and the intelligence map

Clustering ignores churn labels and uses a weighted representation of amounts, tenure, contract and service adoption. In K-Means, allocate each transformed row to its nearest centroid, then recompute centroids. Inertia necessarily falls as the number of centers rises. The selection checks minimum segment size, stability across repeated fits and silhouette, and picks a coarse solution where competitive. Hierarchical and DBSCAN candidates provide context. The frozen benchmark has two K-Means segments.

PCA rotates a centered matrix into orthogonal directions of descending variance. If `Xc = X − μ` and `Vk` contains the first k directions, `Z = XcVk`. For RetainIQ the three displayed coordinates come from the frozen preprocessing and PCA. Segment labels are assigned in the wider feature space. A browser can therefore display overlapping projected clusters while keeping their original labels. The map sends typed point attributes to WebGL, caps pixel density, renders on demand and offers 2D and tabular alternatives.

Read [clustering and PCA](../../analytics/bi/segmentation.py), [projection contract](../CUSTOMER_MAP_DATA_CONTRACT.md), [map view](../../frontend/src/components/workspace/map-view.tsx) and [point buffers](../../frontend/src/components/workspace/map-scene.tsx).

## 5 · Exposure and retention decisions

Benchmark recorded monthly charges sum to 456,116.60 source units. The versioned exposure proxy is `Σ pᵢ × chargeᵢ`, or 141,203.0312 source units across the benchmark. Multiplying a calibrated snapshot propensity by a recorded charge is a ranking and exposure convention. It does not establish income, dates or cash flows.

For an illustrative customer with 50 charge and 0.40 propensity, exposure is 20 source units. With 50% margin, a two-month scenario, constant survival, zero discount and 20% assumed effectiveness, the factor is `0.5 × (1 + 1) = 1` and conditional retained value is 4. A 2-unit contact cost yields 2 units of hypothetical net benefit, or 100% scenario ROI. There is no observed treatment outcome in this example or the source.

Retention planning ranks positive-net-benefit candidates, constrained by budget and capacity with one common cost per intervention. At equal cost and independent candidate values, taking the highest values is optimal under this specific constraint. Heterogeneous costs require a new optimization objective and solver. The What-If simulator validates a proposed change and compares new and original predictions without treating a score difference as a causal intervention estimate.

Read [business calculations](../../analytics/bi/business.py), [Customer 360](../../analytics/bi/customer.py), [retention planning](../RETENTION_OPTIMIZATION.md) and [metric dictionary](../BUSINESS_METRICS_DICTIONARY.md).

## 6 · API, frontend and Copilot

FastAPI maps typed inputs through Pydantic to versioned routes. Repositories use psycopg and explicit SQL. Session claims and minimum required role define a scoped transaction. Route errors contain a stable structure and request ID. Durable PostgreSQL jobs separate imports and report generation from request latency. Keep the worker and API database principals distinct.

Next.js combines route groups, server-side session/workspace resolution and client components for chart, dialog and 3D interaction. Marketing uses a procedural particle continuum and controlled GSAP/Motion reveals. Reduced-motion preferences and WebGL availability choose equivalent fallbacks. Dashboard query strings reproduce selected filters. Bounded API requests and scoped response caching rules protect interactive latency and workspace privacy.

The Copilot maps an allowed topic to real, already authorized analytics. Groq is optional and only receives the product topic and section labels, with permission to suggest a section order. Validate its small response contract and preserve local evidence on failure. No arbitrary analytical SQL is parsed from a question. Full provider setup has separate server credentials and a documented smoke test.

Read the [API reference](../API_REFERENCE.md), [job lifecycle](../BACKGROUND_JOBS.md), [frontend architecture](../FRONTEND_ARCHITECTURE.md), [animation](../MOTION_DESIGN.md) and [Copilot route](../../frontend/src/app/api/workspace-copilot/%5Bscope%5D/route.ts).

## 7 · SaaS permissions and reporting

Supabase manages credentials and verification. The frontend keeps a server-issued session cookie and passes a bearer to FastAPI. FastAPI verifies identity and the current tenant membership. Owners manage membership and billing. Admin, analyst and viewer capabilities follow the authorization matrix. PostgreSQL RLS and role-specific functions enforce the database scope. Private report generation and download re-check the organization. The benchmark uses an isolated read-only scope.

A report job produces CSV, JSON or branded PDF from scoped computed results. CSV neutralizes spreadsheet formulas. The PDF shows report metadata, definitions, assumptions and a supported comparison chart where useful. The Power BI folder provides typed Power Query transformations, DAX, a theme and six page specifications sourced from governed versioned CSVs. No verified date series permits time intelligence. Schema grain and one-way relationships ensure the same dimension can safely filter several facts.

Read the [SaaS operations guide](PHASE_09_SAAS_OPERATIONS.md), [service exports](../../backend/retainiq/services/exports.py), [PDF implementation](../../backend/retainiq/services/report_pdf.py) and [Power BI instructions](../../powerbi/README.md).

## 8 · Monitoring, deployment and tests

Monitoring compares scoped observations against the fixed 4,225-row training reference. Feature shift, score shift and model evaluation are separate panels. Minimum samples and missing or unseen rates accompany divergence. Recent saved scores and process counters are limited in scope and retention. Real production performance needs verified outcomes that are mature for the original score cohort.

Retraining records configuration, split and source checksums, environment, validation and held-out evaluation. Verify trusted artifacts, register a candidate and explicitly review promotion or rollback. The deployment pins an approved version. An activation file records a reviewed decision and is not a replacement for changing and verifying deployed pins.

The deployment guide pairs Next.js with a CPU FastAPI worker and Supabase. For a release, verify migration privileges, HTTPS host allowlists, secrets, readiness, persistent storage and a restore drill. Local verification includes real Postgres isolation and fixture restore tests, browser tests and build checks. Hosted credentials, matching hardware and operating targets require their own evidence.

Read [model operations](PHASE_09_MLOPS.md), [deployment](../DEPLOYMENT.md), [phase evidence](../PHASE_09_PROGRESS.md), [acceptance](../FINAL_ACCEPTANCE_REPORT.md) and [known limitations](../KNOWN_LIMITATIONS.md).

## 9 · Teach it back

- Explain one data invariant, then run the reconciliation script and derive the denominator yourself.
- Trace one customer score through features, threshold and SHAP. Explain why SHAP and the final probability have different units.
- Rebuild a two-feature K-Means or PCA exercise numerically. Compare your output with the corresponding lesson.
- Open the browser and trace a private report to its RLS scoped rows. Demonstrate the owner and non-member tests.
- Present the measured model, use-case boundaries, and which provider and hardware checks were unavailable. Use the [interview guide](../career/INTERVIEW_EXPLANATION.md) or [demo script](../career/DEMO_SCRIPT.md).

The handbook, lectures, diagrams, math, walkthrough, SQL/Power BI tutorials and operating guides are the source material for later document export and packaging.
