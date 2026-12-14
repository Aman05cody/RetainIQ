# RetainIQ SaaS operations

## Account and tenant flow

```mermaid
sequenceDiagram
  actor User
  participant Next.js
  participant Supabase Auth
  participant FastAPI
  participant PostgreSQL
  User->>Next.js: Sign in
  Next.js->>Supabase Auth: Exchange credentials
  Supabase Auth-->>Next.js: Short-lived user access token
  Next.js->>FastAPI: Discover the verified user's workspaces
  FastAPI->>PostgreSQL: Set transaction-local subject and role
  PostgreSQL-->>FastAPI: Active private memberships allowed by RLS
  Next.js-->>User: Secure session cookie and workspace picker
```

The account routes in `backend/retainiq/api/v1/accounts.py` resolve identity before a workspace is selected. They use the same asymmetric JWT verifier as the analytics API. The API never derives authorization from a request email or a client-supplied role. Workspace creation inserts a private organization, profile if necessary, and owner membership in one transaction. The member update function locks the organization, checks current roles, and writes an audit row. The owner cannot be removed through this interface. An administrator can manage analysts and viewers. An organization or user outside the verified workspace is denied.

Workspace invitations create a random token. PostgreSQL stores only its SHA-256 digest and the intended email, role and expiry. Redemption checks a confirmed Supabase email, checks that the inviter still has permission, locks the organization and consumes the token transactionally. An inactive membership requires explicit reactivation. The UI generates a link for the operator to share. It does not send an email.

Retention defaults are validated in FastAPI, checked again by PostgreSQL constraints and saved once per organization. Authorized users see the values prefilled in Retention Studio. The currency remains unspecified for the benchmark and for these source-unit assumptions. A saved default provides an input and creates no retention campaign.

## Supabase setup

Apply the account, invitation, billing and defaults migrations using the approved migration owner. A hosted Supabase project supplies `auth.users`, its confirmed email fields, and `auth.uid()`. A fresh local PostgreSQL test database gets a minimal compatible schema from `supabase/local/bootstrap.sql`.

Set `SUPABASE_URL` on both services, `SUPABASE_PUBLISHABLE_KEY` on Next.js, and `SITE_ORIGIN` to the exact frontend origin. Use an asymmetric Supabase signing key compatible with the existing JWT verifier. Add these complete redirect URLs to the project allowlist, substituting your origin.

- `https://your-origin/workspace-login?mode=confirm&type=email`
- `https://your-origin/workspace-login?mode=confirm&type=recovery`

Set **Confirm signup** and **Reset password** email templates to link to `{{ .RedirectTo }}&token_hash={{ .TokenHash }}`. Keep email verification enabled. Configure email delivery in your Supabase project. The callback opens a confirmation page. Its form exchanges the hash through the backend so email scanners opening its URL do not complete the exchange. Recovery uses a separate ten-minute cookie and routes to the password form. Sign-out clears cookies and attempts provider revocation. Access-token expiry requires signing in again. The frontend does not retain refresh tokens.

Older local PostgreSQL workspaces that already ran the earlier bootstrap need the confirmed-email columns before invitation acceptance. For the local stub only, run the following under the migration owner. Hosted Supabase already manages these columns.

```sql
alter table auth.users add column if not exists email text;
alter table auth.users add column if not exists email_confirmed_at timestamptz;
```

## Stripe test configuration

| Variable | Purpose |
| --- | --- |
| `STRIPE_TEST_SECRET_KEY` | Stripe server credential starting with `sk_test_`. |
| `STRIPE_TEST_PRICE_ID` | A recurring price created in the same Stripe test account. |
| `STRIPE_TEST_WEBHOOK_SECRET` | Signing secret for the test event endpoint. |
| `STRIPE_SITE_ORIGIN` | Trusted HTTPS frontend origin used for return URLs. |
| `BILLING_DATABASE_URL` | Dedicated database login whose only application membership is `retainiq_billing_worker`. |
| `STRIPE_TEST_FREE_BATCH_LIMIT` | Optional maximum number of rows per private batch for workspaces without an active or trialing test subscription. Unset keeps the existing policy. |

Provision the restricted login under the database operator. Grant it membership in the migration-created `retainiq_billing_worker` role. Keep its DSN and the Stripe secrets in the server secret store. The webhook endpoint is `POST /api/v1/billing/test/webhook`. Register test-mode subscription created, updated, and deleted events. Enable the test-mode customer portal in Stripe. Checkout and portal are owner-only. Demo routes have no billing surface.

Webhook verification signs the exact bytes `timestamp + "." + request_body` with HMAC-SHA256 and compares signatures in constant time within a five-minute window. The handler rejects live-mode events. The database function records the Stripe event ID and synchronizes the subscription together. Duplicate events return a successful acknowledgement, and older events cannot overwrite a newer state. The ordinary authenticated database role lacks execute permission on the writer function. Checkout return URLs never activate entitlements. Hosted Supabase and Stripe require separate verification with their test credentials and account settings.

## Exercises

1. Explain why account discovery verifies the JWT without assuming an existing organization. Follow the active-membership query and find the independent customer API scope check.
2. Draw the transaction order for two simultaneous invitation redemption attempts. Explain why locking the row before consuming the token prevents reuse.
3. Compare a duplicated Stripe event ID with a different event that arrived late. Find the SQL that treats them differently.
4. Set a retention default in one disposable workspace and verify a different workspace cannot read it.
