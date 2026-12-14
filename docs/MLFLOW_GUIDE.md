# Local MLflow tracking

The Python trainer uses the MLflow skinny client and a local `mlruns/` file store. Each training configuration produces a parent run and nested runs for each candidate. The parent logs frozen metrics and the bundle with visualizations. The candidate runs log CV, validation, hyperparameters, fits, and calibration evidence. The per-version `.tracking.json` records the run and experiment IDs. If tracking fails, training preserves the verified local bundle, prints an explicit error, writes failure status and exits nonzero.

The local file store uses an explicit compatibility opt-in because MLflow has deprecated this backend. Use a database-backed tracker for a later shared deployment.
The interactive server is an optional tool install and can be launched from the repo root in PowerShell. It uses the same local file store. Keep it loopback-only.

```powershell
$env:MLFLOW_ALLOW_FILE_STORE = "true"
$storeUri = [uri]::new((Resolve-Path mlruns).Path).AbsoluteUri
uvx --python 3.11 --from "mlflow==3.10.1" mlflow ui --host 127.0.0.1 --port 5000 --backend-store-uri $storeUri
```

Open http://127.0.0.1:5000 and select **RetainIQ / IBM Telco propensity**. Git ignores bundles and tracking data. Keep artifact ownership under local operator control. No paid endpoint is involved.
