# RetainIQ release checklist

The source and local end-to-end checks are ready for the next release review. Use this record when the owner authorizes the separate Final Master Prompt.

## Repository package

- [x] README, architecture, Windows startup, contribution, security, and changelog docs prepared.
- [x] Developer-only data, keys, caches and model artifact folders excluded from default Git adds.
- [x] Governed benchmark source and exact model checksums documented.
- [ ] Select a repository license and review third-party redistribution for every packaged file.
- [ ] Review the actual staged contents for credentials and private records before creating the first release commit.
- [ ] Preserve the pinned model and segmentation artifacts in trusted storage and rehearse their initialization on the chosen host.

## Staging and deployment

- [x] Next.js production build and local service readiness verified.
- [x] Local database isolation and disposable restore tested.
- [x] Container recipe, health check, Compose and no-secret pull-request workflows configured.
- [ ] Run full Docker image build and runtime readiness from a clean supported environment.
- [ ] Run remote CI and record backend, browser, build and audit results.
- [ ] Confirm hosting plan, cold-start and request deadlines, artifact and worker lifetimes, memory and database connection budget.
- [ ] Provision approved secret stores and exact front/back origins. Run hosted Supabase email and token tests, Stripe test portal and signed events, and an authenticated Groq smoke.
- [ ] Verify backup encryption, access controls, scope, restore and agreed RTO/RPO for the real deployment.
- [ ] Refresh and validate the benchmark in Power BI Desktop where available.

## Publication and learning materials

- [x] Course, source walkthrough, diagrams, mathematics, handbook and role-specific interview materials prepared.
- [x] [Screenshot locations and capture checks](assets/release/screenshots/README.md) documented.
- [ ] After explicit release authorization, push and publish to the approved channels.
- [ ] Capture actual public screenshots after the production smoke test, review contents, and prepare the standalone learning ZIP.
- [ ] Use the approved live links and screenshots for the separately authorized portfolio integration.

See [the acceptance report](FINAL_ACCEPTANCE_REPORT.md) and [deployment guide](DEPLOYMENT.md).
