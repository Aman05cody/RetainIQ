# Backend security controls

| Concern | Control |
| --- | --- |
| Object authorization | Verified membership, tenant predicates, composite joins and RLS |
| Credentials and SSRF | Environment-injected DSNs, fixed HTTPS JWKS origin, no client-directed outbound requests |
| Resource consumption | Check declared and streamed request bytes, cap imports, pages, map points and batches, bound inference slots and pending jobs |
| Injection or mass assignment | Bind SQL values, use fixed identifier maps and validate Pydantic write bodies |
| Unsafe files | Strict UTF-8 header, content checks, private temporary directory and audited expiry |
| Artifact execution | Only load operator-selected, checksum-verified trusted bundles |
| Export access and spreadsheet formulas | Recheck role and ownership, use attachment headers, guard formula prefixes and expire downloads |
| Cross-origin requests | Exact environment-specific origins and trusted host allowlist |
| Leaked telemetry | Safe error codes and request IDs, route templates instead of uploaded contents or raw URL parameters |

The limiter keys the ASGI peer IP plus route scope and is process-local. An ingress should handle TLS, trusted forwarding, distributed quotas and shutdown deadlines. Shared proxies and NAT can group callers. Audit events are append-only through the app and administrator-visible. Restrict operational log access and set retention at the hosting layer. Expired data may remain in database backups or WAL until infrastructure retention removes it.

`/api/v1/admin/metrics` exposes only process-local inference counts, timing and validation counters associated with the current organization. Workspace owners and administrators can correlate request IDs with operator-managed logs. Cross-workspace service statistics remain internal. Readiness reports dependency status without exposing paths or secrets.
