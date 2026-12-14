# Lecture 24 · HTTP, REST, FastAPI and Pydantic

## Prerequisites

Know functions, JSON and basic client/server roles.

## Learning objectives

- Interpret methods, paths, headers and status codes.
- Explain request and response validation.
- Trace a read-only route through tenant scope.

## Concepts and terminology

An HTTP client sends a method and resource path, optional headers, and a body. Status codes distinguish a successful response from invalid input, permission denial and unavailable dependencies. A request ID lets a user and operator correlate one failure without revealing a token.

FastAPI dependencies resolve the request actor and database scope, Pydantic validates structured arguments, and the handler maps domain rows to a versioned response. OpenAPI documents this contract so the frontend can use generated types.

## Formula or engineering rule

Responsibility chain: authenticated scope + validated filter → authorized repository read → typed response. For bounded pages, read one extra row to determine whether a next offset exists.

## Worked example

An illustrative GET /api/v1/customers?limit=25 returns up to 25 records and an optional next offset. Without a valid bearer credential the private route returns 401. A globally authenticated person outside the requested tenant receives 403.

## Read the RetainIQ implementation

Open [backend/retainiq/api/v1/routes.py](../../../backend/retainiq/api/v1/routes.py#L59), lines 59–70. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
@read.get("/customers", response_model=types.CustomerPage, tags=["Customers"])
def customers(scope: ScopeDep, filters: Filters):
    rows = svc.customer_page(scope, filters)
    return {
        "items": [svc.customer_payload(r) for r in rows[: filters.limit]],
        "limit": filters.limit,
        "offset": filters.offset,
        "next_offset": filters.offset + filters.limit
        if len(rows) > filters.limit
        else None,
        "demo": scope.demo,
    }
```

1. The route declares the HTTP method and a typed page response.
2. The filter contract limits and validates incoming arguments.
3. The scope dependency resolves identity and tenant before data access.
4. The route returns a bounded page plus pagination information.

The companion guide explains the adjacent workflow and its assumptions. [docs/BACKEND_ARCHITECTURE.md](../../../docs/BACKEND_ARCHITECTURE.md)

## Workflow

```mermaid
flowchart LR
    N0["HTTP request"] --> N1
    N1["Dependency auth"] --> N2
    N2["Pydantic input"] --> N3
    N3["Scoped service"] --> N4
    N4["OpenAPI response"]
```

## Common mistakes

- Using 200 for an unsuccessful execution while hiding the real error.
- Trusting a client-supplied role.
- Sending raw SQL errors to the UI.

## Debugging

Read the contract and use a sanctioned demo endpoint first. Check the request ID and status, and distinguish input validation from missing service readiness.

## Practice

Describe the behavior of POST when queuing a report and GET when downloading the completed file.

### Solution and how to verify it

POST creates a durable job and returns 202 with an identifier. GET reads the resulting file only once that job has completed and access is verified.

## Interview questions

**Why return 202 for a background job?**

It acknowledges acceptance without promising completion in the same response.

**What does OpenAPI provide?**

A machine-readable schema for methods, paths and structured request/response contracts.

## Quick revision

Use the status code, input contract, request ID and tenant scope to locate errors.
