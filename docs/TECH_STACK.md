# Technology stack

## Phase 1

| Layer | Versions and purpose |
| --- | --- |
| Runtime | Node.js 24 LTS and Python 3.11.18 for native development. npm installs the web project and uv 0.13.9 manages the Python environment. |
| Web | Next.js 16.5.1 App Router, React and React DOM 19.3.1, strict TypeScript 5.9.3. |
| UI | Tailwind CSS and its PostCSS plugin 4.3.5, a source-owned shadcn/ui Button, Radix Slot 1.5.3, class-variance-authority 0.7.1, clsx 2.1.1, tailwind-merge 3.7.3, Lucide React 1.91.0, and next-themes 0.4.6. |
| Quality | ESLint 9.39.4, eslint-config-next 16.5.1, and Prettier 3.10.2. ESLint 9 matches the peer requirements of the current Next.js ruleset's React, accessibility, and import plugins. Recheck compatibility when upgrading the ruleset. |
| API | FastAPI 0.168.0, Uvicorn 0.56.0, Pydantic Settings 2.16.4, and lock-resolved Pydantic 2.14.4. |
| API tests | Pytest 9.2.0 and httpx2 2.18.1 for the FastAPI and Starlette test client. |
| Automation | Optional Docker Compose and a GitHub Actions workflow for Linux and Windows checks. |

Direct dependencies use exact versions. The npm and uv lockfiles record resolutions for transitive dependencies as well. Keep the lockfiles under version control and update them deliberately.

## Future additions

| Need | Planned tools |
| --- | --- |
| Identity, tenancy, and storage | Supabase Auth, PostgreSQL row-level security, Supabase private storage |
| Point-in-time modeling and evaluation | Pandas, NumPy, SciPy, scikit-learn, XGBoost, LightGBM, SHAP, MLflow |
| Motion and graphical exploration | Motion, GSAP, Three.js, React Three Fiber, Recharts, Plotly |
| Operations and integrations | SQL, Power BI, Groq, Stripe test mode, and Playwright for recurring browser coverage |

Introduce these dependencies when the corresponding users and workflows reach implementation. ML should use CPU-friendly estimators and bounded thread counts. Future 3D work should be lazy-loaded and have a lower-cost view suitable for integrated graphics.

## Phase 2 data tooling

The optional Python data group uses Pandas 2.3.3, NumPy 2.3.5 and Psycopg 3.2.13 with its binary distribution. PostgreSQL 16 runs the Supabase-compatible migrations and reporting SQL. The normal application runtime retains the Phase 1 dependency set.

## Phase 4 local model tooling

The optional modeling group adds XGBoost CPU 3.1.3, LightGBM 4.6.0, SHAP 0.50.0 and MLflow Skinny 3.10.1. Training reuses the Phase 3 scikit-learn 1.7.2 and analysis stack. The serving bundle is local Python and does not change the FastAPI dependencies or routes.
