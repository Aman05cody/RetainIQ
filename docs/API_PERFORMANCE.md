# Phase 6 API performance

Measurements use one loopback Uvicorn process and PostgreSQL 16.2 on a Linux x86-64 cloud development host with an AMD EPYC 7763 and a two-CPU cgroup quota. Model and segmentation versions were pinned and CPU thread limits were set to one. The public benchmark contains 7,043 records. The following warm run used one warm-up request per route and eight measured requests per route. Concurrent customers used four client threads and eight total requests. Shared host load can change these timings. The nearest-rank p95 is the largest measurement in an eight-request sample.

| Operation | Median ms | p95 ms | JSON bytes |
| --- | ---: | ---: | ---: |
| Health live | 61.75 | 121.39 | 68 |
| Customer list, 25 rows | 607.17 | 1,004.99 | 15,855 |
| Single prediction | 506.08 | 1,142.35 | 577 |
| Transient batch, eight records | 1,083.61 | 1,972.07 | 4,643 |
| Individual SHAP | 654.72 | 1,006.60 | 2,429 |
| Executive overview | 1,011.20 | 1,880.54 | 1,111 |
| Customer 360 | 165.16 | 342.04 | 1,403 |
| Map, 400 points | 2,392.43 | 5,139.32 | 127,530 |
| What-if | 433.39 | 1,155.16 | 1,192 |
| Customer list, four concurrent clients | 629.79 | 1,111.17 | 15,855 |

The original customer shape took 13.53 s in one live HTTP trace and 5.98 s in a scoped SQL `EXPLAIN ANALYZE`. That plan repeatedly executed a security-definer membership check for each joined row. The follow-up migration lets RLS reuse an equivalent membership set, and the query drops a forced materialization boundary so PostgreSQL can push selective filters. The steady-state table is for the revised query. This before/after comparison uses different observation methods and host load.

One cold SHAP request took 45.41 s in the shared environment while Matplotlib built its font cache. Cold requests and process startup are excluded from the warm measurements. A writable persistent `MPLCONFIGDIR` helps avoid rebuilding the cache. The map computes the fitted coordinates and statistics over the bounded eligible cohort before selecting the response points, which is why limiting payload size does not remove all compute work. No tenant analytics responses are cached.

Reproduce on a prepared local API process. Temporarily set `DEMO_RATE_PER_MINUTE=300` in the local server environment, restart the API, then run the collection. Keep other development workloads idle for a cleaner run.

```powershell
uv run --project backend --locked python scripts/phase06_api.py --origin http://127.0.0.1:8002 --samples 8 --output data/reports/api/performance.json
```

For import timing, set `RETAINIQ_IMPORT_TIMING_OUTPUT` to a local path and run `backend/tests/test_platform.py -k private_csv` as described in the learning guide. This measures submission through observed completion on a disposable database with a clearly labeled two-row synthetic fixture. It includes queue wait, worker commit and 150 ms client polling. See [the development log](../DEVELOPMENT_LOG.md) for the recorded observation. This is a development profile. A projected load or production capacity claim requires dedicated representative testing.
