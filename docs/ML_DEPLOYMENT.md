# Deploying the fitted model

Phase 6 exercised the frozen Phase 4 artifact `4fd18808f1e672d0` and segmentation `e598080f5b3b8fa7`. Configure the versions explicitly. Keep trusted artifact directories alongside the pinned Python dependency groups, or set `ARTIFACT_ROOT`. Missing and incompatible artifacts degrade readiness and the affected compute routes return 503.

`ml.registry.load_bundle` verifies a manifest before deserializing. Checksums detect mismatched bytes. The manifest and estimator both require a trusted release source because joblib can execute code during loading. The API accepts feature data only. `InferenceService` validates relationships, preprocesses values, calibrates the score, applies the stored threshold and assigns a risk band.

SHAP decomposes raw output into a baseline and signed feature contributions. Sum those values to reconstruct `raw_output`. A raw log-odds contribution and a calibrated probability difference have distinct units. What-if score changes are model sensitivities. PCA scores are unitless projections along fitted variance-maximizing directions. The API reuses the fitted coordinate and clustering transforms.

Financial exposure multiplies recorded charges by cross-sectional benchmark propensity. Unknown currency and horizon stay null. The metadata endpoints surface the frozen validation and held-out methodology with split labels. See [model evaluation](MODEL_EVALUATION.md), [SHAP](EXPLAINABLE_AI.md) and [clustering evaluation](CLUSTERING_EVALUATION.md).

## Verify and transfer the frozen versions

The local release candidate has these manifest SHA-256 values.

| Directory under `ARTIFACT_ROOT` | Manifest SHA-256 |
| --- | --- |
| `retainiq-ml/4fd18808f1e672d0/` | `deb707f449f1e44f5f34840de8aaa7d9b065ec7ba12bc289ccc56201195a458a` |
| `retainiq-segmentation/e598080f5b3b8fa7/` | `f609570f980e62da003cd0278b84ddd2e3b606387366d1ce961df376f04b6faa` |

From the approved local registry, copy the two complete version directories to an operator-controlled location on the target host. Keep the directory tree and manifests intact. In PowerShell, use `Get-FileHash -Algorithm SHA256 -LiteralPath <path-to-manifest.json>` and compare each manifest to the pinned value. Mount the destination read-only as `ARTIFACT_ROOT`. On startup the service verifies every listed file. Transfer uses the existing fitted model and preserves its evaluation and thresholds. The source repository excludes the joblib bundles. The [training guide](MODEL_TRAINING.md) documents how to reproduce the methodology and version a new fit when the frozen artifacts are unavailable.

Run the [readiness gate](DEPLOYMENT.md#native-windows-development) after initialization. Database migrations, a governed benchmark import and published BI run are separate prerequisites for analytics. Use least-privilege API and worker DSNs for the deployed service.
