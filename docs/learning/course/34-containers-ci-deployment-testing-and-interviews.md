# Lecture 34 · Containers CI deployment testing and interviews

## Prerequisites

Know a server port, environment variables, Git commits and the request lifecycle from Lecture 24.

## Learning objectives

- Follow the project from local build to readiness checks.
- Explain security boundaries, realistic deployment costs and what the verified tests prove.

## Concepts and terminology

A Docker build pins tools and installs locked dependencies before copying application source. A container is a runtime process with configured ports, files and identity. FastAPI's readiness check tests its ability to serve requests, whereas process liveness measures whether it is running. Keep trusted model volumes read-only and database credentials in server configuration.

GitHub Actions runs clean builds, type checks, lint, data/ML tests and dependency checks. Hosted auth, payments, Power BI refresh and GPU need explicit environments or manual follow-up. Verify migration grants, backup restore, HTTPS and private download behavior before deploying a tenant.

Use an interview claim you can reproduce: read a stored model version and holdout AP, trace one denominator, and explain what unverified production outcomes would change. The release plan targets Vercel and CPU inference; local benchmarks cannot project capacity or cost.

## Formula or engineering rule

A rough memory floor is the sum of measured steady process working sets plus workers, database and headroom. Peak batch memory and concurrent requests matter more than a one-time idle measurement.

## Worked example

The local snapshot measured 420,416 KiB API RSS and 167,216 KiB Next RSS. Their total is 587,632 KiB or about 574 MiB, before PostgreSQL, worker overlap, and additional parallel work. A 512-MiB combined container would not match those measured steady processes.

## Read the RetainIQ implementation

Open [backend/Dockerfile](../../../backend/Dockerfile#L1), lines 1–15. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```text
FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 UV_NO_PROGRESS=1 \
    PYTHONPATH=/app:/app/backend ARTIFACT_ROOT=/artifacts MPLCONFIGDIR=/tmp/retainiq-matplotlib \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RUN pip install --no-cache-dir uv==0.13.9
COPY backend/pyproject.toml backend/uv.lock ./backend/
RUN uv sync --project backend --locked --no-dev --group data --group analysis --group modeling --python /usr/local/bin/python
COPY --chown=10001:10001 backend/retainiq ./backend/retainiq
COPY --chown=10001:10001 analytics ./analytics
COPY --chown=10001:10001 ml ./ml
USER 10001:10001
EXPOSE 8002
CMD ["/app/backend/.venv/bin/python", "-m", "uvicorn", "retainiq.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8002", "--no-access-log"]
```

1. The slim Python base and working directory define the runtime root.
2. Environment settings include artifact location and conservative CPU thread limits.
3. Install the pinned uv version and sync locked dependency groups before copying source.
4. The app, analytics and ML code are copied into fixed paths.
5. A numeric unprivileged user runs Uvicorn on port 8002 using the configured application factory.

The companion guide explains the adjacent workflow and its assumptions. [docs/DEPLOYMENT.md](../../../docs/DEPLOYMENT.md)

## Workflow

```mermaid
flowchart LR
    N0["Locked code and dependencies"] --> N1
    N1["CI checks"] --> N2
    N2["Configured services"] --> N3
    N3["Readiness gate"] --> N4
    N4["Verified demo and review"]
```

## Common mistakes

- Treating a checked Docker recipe as evidence that its complete container ran.
- Publishing an image or logs containing an environment key.

## Debugging

Check the build context and lock first. If startup succeeds but readiness fails, inspect each component status and verify the local database roles and artifact checksums. Capture request IDs and repeat the exact run before reporting the result.

## Practice

Stage a dry-run release explanation with two tests, one security control and one outstanding external dependency.

### Solution and how to verify it

Show the PostgreSQL restore isolation check and a Playwright mobile workflow, then explain backend tenant checks plus RLS. State that hosted Supabase email round-trips still require configured credentials and SMTP.

## Interview questions

**How would you design a rollback?**

Preserve a tested artifact and image, verify compatible migrations and permissions, record a decision, then drill restore and readiness before use.

**What is the difference between dependency scanning and penetration testing?**

An audit compares dependency versions to known advisories; a penetration test examines concrete app attack scenarios under authorization.

## Quick revision

Build reproducibly, verify readiness, test boundaries, document unavailable integrations, and keep publication a separate authorized action.
