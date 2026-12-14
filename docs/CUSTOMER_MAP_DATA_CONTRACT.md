# Customer map data contract

Generated `data/reports/bi/customer_map.json` uses schema version `1.0`. Its manifest declares the frozen model, segmentation, total customer population, returned sample count and null prediction horizon. Coordinates `pc1`, `pc2`, and `pc3` are floating-point PCA projections. Axis ranges cover the full scope. Each segment has label, color, sample-independent size, centroid, and 90th-percentile projected radius from that centroid. These radii describe dispersion in three dimensions and should be rendered as guides.

| Point key | Type and meaning |
| --- | --- |
| `customer_ref` | 24 hexadecimal characters from scoped HMAC. Stable for the same input scope and operator key. |
| `segment_id`, `segment_name` | Registry version-specific membership and assigned label. |
| `pc1`–`pc3` | Numeric coordinates with mathematical, version-specific units. |
| `propensity`, `risk_category`, `value_tier` | Frozen benchmark score and descriptive categories. |
| `monthly_charges`, `tenure_months` | Listed source charge units and tenure in months. |
| `contract`, `internet_service` | Snapshot service data for filters. |

The [map function](../analytics/bi/customer.py) filters authorized rows before sampling by segment, risk, value tier, contract, internet and tenure bounds. It orders by opaque reference within segments and takes points round-robin. The default exported limit is 1,500. The sample does not estimate segment sizes; use the full counts. A visual-only client can filter the included points. For accurate filtered coverage, apply filters to the full `customer_projection.csv` (checksum recorded in the report) and regenerate the sample. A future authenticated adapter should expose response counts and accessible row equivalents. No source IDs, demographics, or contact values belong in the map. Pseudonymous rows still require appropriate access control.
