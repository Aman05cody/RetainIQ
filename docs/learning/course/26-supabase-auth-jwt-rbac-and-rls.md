# Lecture 26 · Supabase Auth, JWT, RBAC and RLS

## Prerequisites

Know HTTP headers, cryptographic signatures and tenant membership.

## Learning objectives

- Differentiate authentication from authorization.
- Trace token validation and scoped SQL identity.
- Explain tests needed for membership and role changes.

## Concepts and terminology

Supabase authenticates a user. A JWT contains claims such as issuer, subject, audience and expiration. Verification checks the signature against trusted provider keys and validates claims; decoding without verification is insufficient. User credentials remain with managed Auth.

Role-based access control checks current role for an operation. Row-level security constrains query results even if application queries have a bug. RetainIQ sets a role and current subject for one transaction, then resolves scope independently of browser-provided labels. Workspace invites bind a signed-in account's confirmed email to a single-use secret digest.

## Formula or engineering rule

Allow tenant mutation only when verified token ∧ active membership ∧ required role ∧ private workspace ∧ resource ownership all hold.

## Worked example

An illustrative viewer has a valid token for organization A. That viewer can read A but cannot issue invites or modify account access. Supplying B's identifier as a request header does not create membership in B.

## Read the RetainIQ implementation

Open [backend/retainiq/dependencies/auth.py](../../../backend/retainiq/dependencies/auth.py#L64), lines 64–77. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```python
            claims = jwt.decode(
                token,
                key.key,
                algorithms=[header["alg"]],
                issuer=self.issuer,
                audience=self.audience,
                options={"require": ["exp", "iat", "sub", "aud", "iss"]},
            )
            if claims.get("role") != "authenticated":
                raise jwt.InvalidTokenError("Expected user access token")
            return UUID(claims["sub"])
        except jwt.PyJWKClientConnectionError:
            raise ApiError(
                503,
```

1. Use issuer and audience to bind the token to the configured project.
2. Require expiration, issue time, subject, audience and issuer.
3. Verify only the expected algorithms and signed authentication role.
4. Convert the verified stable subject into the database identity.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_09_SAAS_OPERATIONS.md](../../../docs/learning/PHASE_09_SAAS_OPERATIONS.md)

## Workflow

```mermaid
flowchart LR
    N0["Provider Auth"] --> N1
    N1["Verified JWT"] --> N2
    N2["Current membership"] --> N3
    N3["Transaction-local identity"] --> N4
    N4["RLS"]
```

## Common mistakes

- Trusting claims read without checking the signature.
- Treating a static role cookie as authoritative.
- Storing privileged provider credentials in browser-visible configuration.

## Debugging

Reproduce with locally signed fixture tokens using the expected issuer and audience, then vary role and scope. Use provider logs for email verification and never print a live token.

## Practice

Write a test matrix for owner, administrator, analyst and viewer during invitation creation and acceptance.

### Solution and how to verify it

Owner can issue admin, analyst or viewer invites. Admin can issue analyst/viewer invites. Analysts and viewers are denied. Redemption needs the intended verified email and unused unexpired token; an outsider and replay must be rejected.

## Interview questions

**Why verify membership every request?**

Roles and access can be revoked while a signed session is still valid.

**How do RBAC and RLS complement one another?**

RBAC controls actions; RLS enforces which rows the session can touch even if a query path changes.

## Quick revision

Verify identity, recheck membership, use scoped roles, and never assume a successful login authorizes tenant data access.
