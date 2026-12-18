"""Publish a pinned, precomputed benchmark through the governed SQL publisher."""
import gzip
import hashlib
import json
import os

import pandas as pd
import psycopg

from analytics.bi.database import publish


def main():
    dsn = os.environ["RETAINIQ_PUBLICATION_DSN"]
    with psycopg.connect(dsn, connect_timeout=8) as connection:
        with connection.cursor() as cursor:
            cursor.execute("select part,payload from retainiq_artifacts.publication_chunks order by part")
            archive = b"".join(bytes(row[1]) for row in cursor)
    if hashlib.sha256(archive).hexdigest() != os.environ["RETAINIQ_PUBLICATION_SHA256"]:
        raise ValueError("Publication checksum mismatch")
    data = json.loads(gzip.decompress(archive))
    if (data["model"] != os.environ["MODEL_VERSION"]
            or data["version"] != os.environ["SEGMENTATION_VERSION"]):
        raise ValueError("Publication versions differ from deployment")
    frame = pd.DataFrame(data["rows"], columns=data["fields"])
    result = publish(dsn, data["import_id"], data["run_key"], data["lineage"],
                     data["model"], data["version"], data["profiles"], frame, data["config"])
    print(json.dumps({"event": "benchmark_publication", **result}), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Connection parameters and SQL values must never enter deployment logs.
        print(json.dumps({"event": "benchmark_publication_failed", "type": type(exc).__name__,
                          "sqlstate": getattr(exc, "sqlstate", None)}), flush=True)
        raise SystemExit(1) from None
