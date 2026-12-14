"""Execute the public demo API collection or measure warm local HTTP latency."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import statistics
import time
from urllib.request import Request, urlopen

FEATURES = {
    "customer_id": "illustrative-input",
    "tenure_months": 24,
    "monthly_charges": 62.40,
    "contract": "Month-to-month",
    "internet_service": "DSL",
}


def call(origin, path, body=None):
    request = Request(
        f"{origin}/api/v1{path}",
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    started = time.perf_counter()
    with urlopen(request, timeout=35) as response:
        raw = response.read()
    return (time.perf_counter() - started) * 1000, len(raw), json.loads(raw)


def endpoints(ref):
    return {
        "health": ("/health/live", None),
        "customers": ("/demo/customers?limit=25", None),
        "single": ("/demo/predictions/single", {"features": FEATURES}),
        "batch_8": ("/demo/predictions/batch", {"records": [FEATURES] * 8}),
        "shap": ("/demo/predictions/explain", {"features": FEATURES}),
        "analytics": ("/demo/analytics/overview", None),
        "customer_360": (f"/demo/customers/{ref}/360", None),
        "map_400": ("/demo/intelligence-map?points=400", None),
        "what_if": (
            "/demo/simulations/what-if",
            {
                "customer_ref": ref,
                "changes": {"contract": "Two year"},
                "explain": False,
            },
        ),
    }


def summarize(samples):
    durations = sorted(duration for duration, _, _ in samples)
    return {
        "requests": len(samples),
        "p50_ms": round(statistics.median(durations), 2),
        "p95_ms": round(durations[math.ceil(len(durations) * 0.95) - 1], 2),
        "response_bytes": samples[-1][1],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="http://127.0.0.1:8002")
    parser.add_argument(
        "--samples", type=int, default=0, choices=range(21), metavar="0–20"
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument("--examples", type=Path)
    arguments = parser.parse_args()
    origin = arguments.origin.rstrip("/")
    readiness = call(origin, "/health/ready")[2]
    ref = call(origin, "/demo/customers?limit=1")[2]["items"][0]["customer_ref"]
    examples, timings = {}, {}
    for name, parameters in endpoints(ref).items():
        warm = call(origin, *parameters)
        examples[name] = warm[2]
        if arguments.samples:
            results = [call(origin, *parameters) for _ in range(arguments.samples)]
            timings[name] = summarize(results)
    if arguments.samples:
        with ThreadPoolExecutor(max_workers=4) as executor:
            timings["customers_concurrent_4"] = summarize(
                list(
                    executor.map(
                        lambda _: call(origin, "/demo/customers?limit=25"), range(8)
                    )
                )
            )
    result = {"readiness": readiness, "demo_customer_ref": ref, "warm_http": timings}
    for path, data in ((arguments.output, result), (arguments.examples, examples)):
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
