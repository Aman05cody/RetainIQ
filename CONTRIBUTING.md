# Contributing to RetainIQ

Read [AGENTS.md](AGENTS.md), [architecture](ARCHITECTURE.md), and [the Windows setup guide](docs/SETUP_GUIDE.md). Work on a focused branch. Use the locked UV and npm environments, and supply separate local test credentials. By default, tests use fixtures and the approved benchmark.

- Preserve frozen model, segmentation and benchmark artifacts. Record a new version and its evidence for intentional algorithm changes.
- Test authorization through normal API entry points. Use disposable organizations and databases. Keep migration ordering intact.
- Keep environment files, private imports, provider credentials and generated release artifacts out of changes. Apply additive migrations in staging and record the tested rollback approach.
- Run backend Pytest, frontend lint, TypeScript, build and relevant Playwright tests. Formatting is checked with Prettier. CI integration with approved artifacts and provider accounts needs a separately configured environment.
- Update the development log and the documentation for user-visible behavior. Include measured results and identify external checks that could not run.
