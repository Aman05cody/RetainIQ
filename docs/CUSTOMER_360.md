# Customer 360 offline service

```mermaid
flowchart LR
    A[Authorized import scope] --> B[Opaque customer reference]
    B --> C[Customer 360 lookup]
    C --> D[Subscription and listed charges]
    C --> E[Versioned score segment and priority]
    C --> F[Optional SHAP and human review]
    C --> G[What-if with changed contribution and exposure]
```

[Customer360](../analytics/bi/customer.py) accepts a scoped frame and a loaded inference service. Lookup and batch preserve caller ordering, return structured missing-reference errors, and reuse precomputed score and ranking when explanations are disabled. With explanations enabled, request the exact frozen pipeline, batch SHAP, and present raw log-odds beside the probability. Profile, subscription, financial, observed-status, propensity, segment, priority, recommendation, attribution, warnings and versions appear in the result.

Missing cumulative charges appear as null with a warning. Event timelines, support ticket history, currency and forward horizon are explicitly unavailable. The exported examples contain an opaque identifier rather than source ID or contact data.

What-if accepts supported modifiable attributes such as contract or services. Use the Phase 4 input schema to reject contradictory subscriptions and immutable or protected fields. Both cases use the same bundle, and changed monthly charge adjusts the exposure calculation. Output includes before-and-after propensity, risk tier, exposure, attributed raw-scale deltas, and warnings. A future FastAPI handler must resolve tenant membership and import scope before constructing this offline service.
