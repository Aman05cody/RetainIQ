# Supabase access tokens

Set `SUPABASE_URL` to the HTTPS origin of a Supabase project configured for asymmetric signing. RetainIQ derives the issuer by appending `/auth/v1` and obtains keys from `/auth/v1/.well-known/jwks.json`. Supply a user access token and active workspace UUID.

```powershell
Invoke-RestMethod http://127.0.0.1:8002/api/v1/me -Headers @{
  Authorization = "Bearer $env:RETAINIQ_ACCESS_TOKEN"
  'X-Organization-ID' = $env:RETAINIQ_ORGANIZATION_ID
}
```

In `dependencies/auth.py`, `get_unverified_header` reads the algorithm and key ID solely to select the verification key. `get_signing_key_from_jwt` resolves that key. `jwt.decode` verifies ES256 or RS256 plus issuer, audience, expiration, issued-at time and subject. The role claim must equal `authenticated`, and the subject must parse as a UUID. JWKS cache entries last five minutes. PostgreSQL supplies the workspace role and reevaluates active membership on every request and job.

Missing or invalid tokens return 401, an unavailable verifier returns 503, a missing workspace selection returns 400, and denied membership returns 403. Loopback HTTP supports local testing. Legacy symmetric signing must be migrated to an asymmetric signing configuration.

Tests use real ES256 signatures and PostgreSQL with a mocked JWKS response. Live sign-in, refresh and hosted signing-key rotation remain unverified. Provision profiles and memberships through an authorized administrator pending onboarding. Keep access tokens in session handling and privileged credentials on the server.
