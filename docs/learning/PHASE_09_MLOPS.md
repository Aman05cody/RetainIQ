# RetainIQ model operations and monitoring

## Reference and current observations

`ml/drift.py` verifies the same archived Phase 3 split used for the registered model, then reads its training partition. The reference holds only bucket definitions and counts for 4,225 benchmark records. No customer references or outcome rows are exported. The currently loaded bundle supplies the reference model version and source hash. Missing or incompatible reference data produces an unavailable state.

`backend/retainiq/services/monitoring.py` compares up to 2,000 records from the latest authorized snapshot and manual records. A stored prediction sample contains up to 5,000 saved active-version predictions from the last 30 days. Review the cap flags before treating a count as the whole window. Public demo monitoring uses benchmark points. Its comparison overlaps the training reference and demonstrates the method. No real future customer outcomes are asserted.

### Drift measures

For ordered numeric features and propensity, the reference creates up to nine distinct interior decile edges. Its missing bucket remains separate. Both populations use the same edges, including underflow and overflow buckets. Let reference count in bin i be rᵢ and observed count be oᵢ. With K bins, add 0.5 to each count and divide by the sample total plus 0.5K. Write the resulting probabilities as pᵢ and qᵢ. The population stability index is Σ(qᵢ − pᵢ) ln(qᵢ/pᵢ). Smoothing makes zero-count bins finite. If p = (0.5, 0.5) and q = (0.25, 0.75), the two contributions sum to about 0.275. This exceeds the operational review threshold of 0.25.

For categorical features, the reference categories, unseen values, and missing values occupy separate buckets. Jensen–Shannon divergence is half the KL divergence from p to the midpoint m plus half the KL divergence from q to m, using log base 2. The midpoint is (p + q)/2. Identical distributions yield zero. The implementation reports a review threshold of 0.10. Each check requires at least 100 known values in both cohorts. Missingness and unseen-category rates are displayed even when the drift score is unavailable.

These thresholds are operational review signals. They are sensitive to sample size, the initial split and many simultaneous features. Investigate persistent or material effects, score coverage and input quality before acting. Feature drift concerns model inputs. Prediction drift concerns scores. Concept drift concerns the relationship between inputs and outcomes. Only matured, verified future outcomes allow measurement of real performance changes. The frozen holdout metrics describe the benchmark and remain unchanged.

### Observations and retention

The workspace dashboard shows model availability, the observed risk distribution, reference fingerprints, and per-organization request counts, validation failures and mean time. The inference counters are bounded to the most recent 256 organization keys in one process. They reset when a process restarts and do not represent distributed historical telemetry. Invalid HTTP schema requests that are rejected before model inference are outside these model counters. The report has no production model-performance history.

## Candidate training, review and rollback

Run from the project root after completing the existing Phase 2–4 dataset and artifact setup. Use CPU thread limits and an independent candidate directory. This command executes the existing checksum-verified data preparation, fold-local transformations, hyperparameter selection, separate calibration/threshold data, final held-out metrics, and local MLflow tracking. It leaves the active artifacts untouched.

```powershell
$env:PYTHONPATH = "$(Get-Location);$((Resolve-Path backend).Path)"
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
uv run --project backend --locked --group data --group analysis --group modeling python -m ml.train --registry artifacts/retainiq-ml --tracking-store mlruns --trials 6 --folds 5
```

The MLOps CLI verifies the registered manifest, required evidence files, and a real inference example from a trusted registry. It compares the candidate's input contract and dataset/split versions with the approved versions. The validation AP may not decline by more than 0.02 from the active model, and validation Brier may not increase by more than 0.01. These are review guardrails rather than automatic promotion. The frozen holdout metrics stay descriptive. A reviewer must check fairness, operational capacity, scope, latency and any evidence the benchmark lacks.

```powershell
$Version = '4fd18808f1e672d0'
$State = 'artifacts/operations/model-activation.json'
$Review = 'REPLACE-WITH-OPERATOR-NAME'
uv run --project backend --locked --group data --group analysis --group modeling python -m ml.lifecycle inspect --version $Version
uv run --project backend --locked --group data --group analysis --group modeling python -m ml.lifecycle register --version $Version --state $State --reviewer $Review --reason 'Review benchmark reconciliation and inference'
uv run --project backend --locked --group data --group analysis --group modeling python -m ml.lifecycle promote --version $Version --state $State --reviewer $Review --reason 'Initial approved frozen benchmark'
```

The activation record captures the approval and the previous pointer. It does not modify a running process. After approval, configure the API's `MODEL_VERSION`, provision the associated model and segmentation lineage, restart in staging and execute the readiness gate, benchmark reconciliation, authorized inference and predictions smoke tests. A changed model needs a matching registered benchmark run before it can serve the public demo. Keep the last known-good artifacts and matching environment settings. On a subsequent promotion pass `--expected-active` with the current recorded version. For rollback, call `python -m ml.lifecycle rollback --state $State --expected-active $ActiveVersion --reviewer $Review --reason 'Restore prior verified artifact'` using the same environment groups. Then restore the returned active version and compatible segmentation configuration and rerun verification. The rollback command refuses a missing previous pointer.

After reviewing a candidate, build its aggregate reference with `python -m ml.drift --model <version> --output ml/references/<version>.json`. The reference must match that version's training split. Model processes load only operator-trusted archives. A manifest checksum detects corruption and mismatches but is not a signature from a trusted publisher.
