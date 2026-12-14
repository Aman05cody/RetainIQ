# Workspace authorization

| Capability | Owner | Admin | Analyst | Viewer | Public demo |
| --- | --- | --- | --- | --- | --- |
| Read and transient scoring, explanations and simulations | Yes | Yes | Yes | Yes | Pinned run and smaller batches |
| Create and edit manual customers | Yes | Yes | Yes | — | — |
| Archive manual customers | Yes | Yes | — | — | — |
| Validate and import CSV, persist scores, queue jobs | Yes | Yes | Yes | — | — |
| See reports and jobs, download or cancel | Workspace | Workspace | Own | — | — |
| Service counters | Yes | Yes | — | — | — |

Private routes accept an active private organization membership. The database applies membership RLS and the repository uses an explicit organization predicate. Foreign keys reference tenant and resource together. A caller with valid membership sees a 404 for an object outside that scope. A caller without active membership receives 403. Workers recheck the original actor's membership before changing business state. Keep `retainiq` and `retainiq_private` out of Supabase Data API schemas so the HTTP service mediates job and profile write protocols.

The demo loads a fixed IBM Telco benchmark run through a dedicated viewer scoped to an organization of kind `demo`. Headers cannot switch its workspace. Demo routes exclude resource writes and return pseudonymous references. Each route still uses PostgreSQL RLS.
