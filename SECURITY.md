# Security

Use a private project-owner channel for suspected vulnerabilities. If private GitHub reporting is enabled for the eventual repository, use its Security tab. Include the affected version, route and impact with a redacted reproduction. Keep tokens, tenant records and provider values out of issues and screenshots. Rotate a credential if it became visible in a console, screenshot or shared log.

The service uses Supabase asymmetric JWT validation, transaction-local PostgreSQL identity and row-level policies. API, job and webhook logins have separate privileges. Existing reports are checked at download time, expire, and use private cache controls. Billing is explicitly Stripe test mode. Copilot sends only fixed analytical headings to its configured provider and renders authorized evidence from the server. Model bundles come from an operator-owned, checksum-verified registry.

See [the backend security guide](docs/BACKEND_SECURITY.md) and [the Phase 9 acceptance report](docs/FINAL_ACCEPTANCE_REPORT.md) for scope. The checks are an engineering review. A production operator must verify hosted Auth, backup and restore, key rotation, event delivery, and incident procedures before handling private customer data.

## Phase 9 verification scope

| Boundary | Evidence and remaining verification |
| --- | --- |
| Token and membership | Local signed ES256 fixtures exercise expiry, issuer, audience, role and wrong-signing-key rejection. Supabase JWKS retrieval has bounded HTTPS validation. Verify hosted key rotation, revocation and email delivery in staging. |
| Tenant and database access | Local PostgreSQL exercises scoped reads, writes, roles, invites, saved reports, monitor queries and fixture restore. Repository values use bound parameters. Keep dynamic SQL choices on fixed enumerated query paths and use separate operational logins. |
| Upload and export | Request bounds and typed CSV parsing reject unsupported uploads. Report tests verify CSV text neutralization and denial of out-of-scope downloads. The scoped store applies report expiry at retrieval. Report download emits private cache controls. |
| Request envelope | Configured hosts and origins, request size and local request rate limits bound access. Limits are process-local, so distributed protection requires hosting configuration. |
| Billing | HMAC checks exact raw event bytes and timestamp. Fixture tests verify durable deduplication, stale events and live-mode rejection. Test the upstream delivery and host origin with the configured account. |
| Copilot | Origin and private scope guards, narrow topic recognition and bounded response parsing were exercised. The provider receives only known topic and labels. There is no free-form analytical SQL interface. |
| Trusted artifacts | Approved model and segmentation manifests verify identity and checksums before opening local bundles. Keep writable artifact access outside the runtime identity and restrict provenance. |
| Dependency and source review | PyJWT was upgraded after the local lock audit. The follow-up Python and production npm audits returned zero known findings. The text scan reported no candidate matches and there was no Git history at audit time. |

Provider credentials belong in the designated server-side environment or secret store. If a key appeared on-screen during development, rotate it before staging and document rotation without storing the old value.
