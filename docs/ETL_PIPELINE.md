# ETL pipeline and Windows setup

```mermaid
flowchart LR
  A[IBM CSV] --> B[Pin revision and verify SHA-256]
  B --> C[Preserve raw file and acquisition manifest]
  C --> D[Validate schema and clean with Pandas]
  D --> E[Write cleaned CSV and quality reports]
  E --> F[Stream into PostgreSQL staging]
  F --> G[Commit tenant import and related rows]
  G --> H[Export scoped analytics for Power BI]
```

## Acquire and prepare

Use PowerShell from the repository root. Install uv and Python 3.11.18 as in the [setup guide](SETUP_GUIDE.md).

```powershell
Set-Location backend
uv sync --locked --group data
uv run --locked --group data python -m retainiq.data.cli acquire
uv run --locked --group data python -m retainiq.data.cli prepare
Set-Location ..
```

For local acquisition, append `--file "C:\Downloads\Telco-Customer-Churn.csv"` to the acquire command. The file must match the pinned source byte for byte. The acquisition manifest records URL, revision, actual acquisition time, SHA-256 and dimensions. Optional `--data-dir` goes before the subcommand.

The parser checks exact headers and valid UTF-8 CSV framing. It limits input to 32 MiB and 100,000 records, a bounded profile for this CPU-friendly sample flow. Pandas trims text, normalizes known categories, validates types, checks identifier uniqueness and rejects conflicting records. The numerical conversions preserve unusual valid values. NumPy computes distributions on accepted numeric fields. Missing cumulative charges at zero tenure remain NULL. All other missing or invalid required values are rejected with reason codes. CSV record ordinals preserve lineage without storing rejected values in reports. Deterministic cleaning fits no estimator or learned transform. Scaling, imputation, encoding, and feature selection belong inside future training folds.

## Local PostgreSQL

Use Docker Desktop or point the same commands at a local PostgreSQL 16 install with `psql` and a dedicated administrator. Docker services bind to loopback on port 55432. Run this initialization once against a fresh local database. PowerShell prompts keep passwords out of shell history. The generated connection string URL-encodes the password.

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$env:RETAINIQ_POSTGRES_PASSWORD = [System.Net.NetworkCredential]::new("", (Read-Host "Local DB admin password" -AsSecureString)).Password
docker compose -f infrastructure/data.compose.yaml up -d --wait
Get-Content -Raw -Encoding UTF8 supabase/local/bootstrap.sql | docker compose -f infrastructure/data.compose.yaml exec -T postgres psql -v ON_ERROR_STOP=1 -U retainiq_admin -d retainiq
Get-ChildItem supabase/migrations/*.sql | Sort-Object Name | ForEach-Object {
    Get-Content -Raw -Encoding UTF8 $_.FullName | docker compose -f infrastructure/data.compose.yaml exec -T postgres psql -v ON_ERROR_STOP=1 -U retainiq_admin -d retainiq
    if ($LASTEXITCODE -ne 0) { throw "Migration failed: $_" }
}
Get-Content -Raw -Encoding UTF8 supabase/local/demo.sql | docker compose -f infrastructure/data.compose.yaml exec -T postgres psql -v ON_ERROR_STOP=1 -U retainiq_admin -d retainiq
docker compose -f infrastructure/data.compose.yaml exec postgres psql -U retainiq_admin -d retainiq
```

At the `psql` prompt run `\password retainiq_local_etl`, choose the operator password, and then run `\q`. Back in the same PowerShell window:

```powershell
$operatorPassword = [System.Net.NetworkCredential]::new("", (Read-Host "Local ETL password" -AsSecureString)).Password
$env:DATABASE_URL = "postgresql://retainiq_local_etl:$([uri]::EscapeDataString($operatorPassword))@127.0.0.1:55432/retainiq"
Remove-Variable operatorPassword
$demoOrg = "b2000000-0000-4000-8000-000000000001"
Set-Location backend
$run = uv run --locked --group data python -m retainiq.data.cli load --organization-id $demoOrg | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw "Data import failed" }
$run
uv run --locked --group data python -m retainiq.data.cli export --import-id $run.import_id
$env:RETAINIQ_TEST_ADMIN_DSN = "postgresql://retainiq_admin:$([uri]::EscapeDataString($env:RETAINIQ_POSTGRES_PASSWORD))@127.0.0.1:55432/postgres"
uv run --locked --group data pytest
Set-Location ..
```

For native PostgreSQL 16 instead of Docker, start your local database service and run the following from the repository root. These commands assume the native service listens on port 5432 and has the default `postgres` admin role.

```powershell
createdb -h 127.0.0.1 -p 5432 -U postgres -W retainiq
psql -h 127.0.0.1 -p 5432 -U postgres -W -d retainiq -v ON_ERROR_STOP=1 -f supabase/local/bootstrap.sql
Get-ChildItem supabase/migrations/*.sql | Sort-Object Name | ForEach-Object {
    psql -h 127.0.0.1 -p 5432 -U postgres -W -d retainiq -v ON_ERROR_STOP=1 -f $_.FullName
    if ($LASTEXITCODE -ne 0) { throw "Migration failed: $_" }
}
psql -h 127.0.0.1 -p 5432 -U postgres -W -d retainiq -v ON_ERROR_STOP=1 -f supabase/local/demo.sql
psql -h 127.0.0.1 -p 5432 -U postgres -W -d retainiq
```

Run `\password retainiq_local_etl` and `\q` before continuing with the load and export commands. Use your native database port and admin credentials in the environment variables. Preserving the database allows subsequent loads to return `already_imported`. The database test suite creates and removes its own randomly named local database and operator role. The CI unit suite can run without the PostgreSQL admin DSN. See [schema and tenancy](DATABASE_SCHEMA.md) for hosted provisioning requirements. Phase 2 data access is through the CLI and SQL.

## Transaction and outputs

The loader checks the raw file and processed artifact hashes and rechecks current demo membership. A transactional insert reserves the unique import version. Concurrent requests for the same key serialize on the uniqueness constraint. Psycopg streams 64 KiB chunks into a temporary table, using a checked input header and transactional COPY. Parameterized inserts deduplicate customer identities, create one snapshot and one observed outcome per accepted record, and append the audit event. Any failure rolls back the whole import. The CLI emits JSON progress, result or error categories without credentials. Use the data-quality JSON and rejected-record CSV to trace input failures.

Export uses a repeatable-read transaction and an explicit import identifier. Output files and checksums appear under `data/reports/ibm-telco-churn/powerbi/<import-id>/`. The manifest is written last with the demo classification and import lineage. Compare its file checksums before using a copied export. Database exports contain opaque internal identifiers and benchmark fields. Keep them local. Stop the optional container with `docker compose -f infrastructure/data.compose.yaml down`.
