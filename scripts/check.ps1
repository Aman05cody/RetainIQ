$ErrorActionPreference = "Stop"
$repository = Split-Path -Parent $PSScriptRoot

Push-Location (Join-Path $repository "backend")
try {
    uv run --locked pytest
    if ($LASTEXITCODE -ne 0) { throw "Backend tests failed (exit $LASTEXITCODE)." }
} finally {
    Pop-Location
}

Push-Location (Join-Path $repository "frontend")
try {
    foreach ($check in @("format:check", "lint", "typecheck", "build")) {
        npm.cmd run $check
        if ($LASTEXITCODE -ne 0) { throw "Frontend check $check failed (exit $LASTEXITCODE)." }
    }
} finally {
    Pop-Location
}
