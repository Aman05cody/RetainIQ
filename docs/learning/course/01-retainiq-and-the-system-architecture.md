# Lecture 01 · RetainIQ and the System Architecture

## Prerequisites

Recognize that a program can receive input, perform work, and return a result.

## Learning objectives

- Explain the business problem in one minute.
- Identify the browser, API, database, model and worker responsibilities.
- Separate observations from estimates and decisions.

## Concepts and terminology

A subscription business has limited time to review customers who may leave. RetainIQ puts the relevant evidence in one place. A snapshot records what was known about a customer at one moment. An observed churn label is a recorded outcome. A propensity is the model's estimated likelihood in the benchmark setting. The user supplies a contact budget to explore a possible allocation.

A route is a named HTTP entry point. Next.js renders the page and keeps server credentials out of the browser. FastAPI validates and authorizes the request. PostgreSQL owns durable business state. A worker takes work off the request path so large imports and reports can complete independently.

## Formula or engineering rule

Recorded exposure proxy = listed monthly charge × modeled propensity. It has source charge units. The IBM snapshot has no valid forward churn horizon or supported currency.

## Worked example

Illustrative accounts A and B have listed charges of 100 and 50 and propensities of 0.30 and 0.70. Their exposures are 30 and 35. B ranks higher by this proxy despite the lower charge. A retention action still requires eligibility, a cost assumption and human review.

## Read the RetainIQ implementation

Open [backend/retainiq/main.py](../../../backend/retainiq/main.py#L83), lines 83–88. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
    app.include_router(system_router, prefix=prefix)
    app.include_router(platform_router, prefix=prefix)
    app.include_router(accounts_router, prefix=prefix)
    app.include_router(billing_router, prefix=prefix)

    @app.get(f"{prefix}/health/live", tags=["system"])
```

1. The system router handles basic application and health information.
2. The platform router handles data and model workflows.
3. Accounts and billing have separate routers even though they share the version prefix.
4. The readiness endpoint calls the runtime so an HTTP server can be alive before its required artifacts are ready.

The companion guide explains the adjacent workflow and its assumptions. [ARCHITECTURE.md](../../../ARCHITECTURE.md)

## Workflow

```mermaid
flowchart LR
    N0["Browser"] --> N1
    N1["Next server"] --> N2
    N2["FastAPI route"] --> N3
    N3["Scoped SQL or model"] --> N4
    N4["Evidence response"]
```

## Common mistakes

- Equating a probability with an observed outcome.
- Treating the demo as a private customer dataset.
- Assuming readiness follows from an HTTP response alone.

## Debugging

Start at the frontend diagnostics and then call the API readiness URL. If liveness passes and readiness fails, inspect component statuses before touching the UI.

## Practice

Draw the path for downloading a report and mark the point where authorization must be checked again.

### Solution and how to verify it

The browser calls a Next.js download endpoint. It forwards the verified private context to FastAPI. The API checks workspace membership and report ownership or permitted access before returning bytes. The UI alone cannot prove permission.

## Interview questions

**Why use both Next.js and FastAPI?**

Next.js supplies the user interface and a server boundary for session secrets. FastAPI hosts Python analytics and domain authorization.

**Why label the benchmark?**

The benchmark constrains the data scope, the score interpretation, the known units, and the conclusions a user may draw.

## Quick revision

Keep readiness, account membership, observed outcomes, propensity and scenario outcomes conceptually separate.
