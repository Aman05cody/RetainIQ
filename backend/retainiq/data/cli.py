"""Command-line interface for the Phase 2 IBM benchmark data pipeline."""

import argparse
import json
import sys
from pathlib import Path
from uuid import UUID

import psycopg

from retainiq.core.config import Settings
from retainiq.data import database, pipeline


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parents[3] / "data")
    commands = parser.add_subparsers(dest="command", required=True)
    acquisition = commands.add_parser("acquire", help="Verify and preserve the pinned publisher CSV.")
    acquisition.add_argument("--file", type=Path, help="Local byte-identical CSV instead of downloading.")
    commands.add_parser("prepare", help="Validate the CSV and generate cleaned data and quality reports.")
    loader = commands.add_parser("load", help="Atomically load into an authorized demo organization.")
    loader.add_argument("--organization-id", type=UUID, required=True)
    exporter = commands.add_parser("export", help="Export authorized analytical views for one demo import.")
    exporter.add_argument("--import-id", type=UUID, required=True)
    args = parser.parse_args(argv)

    try:
        if args.command == "acquire":
            result = pipeline.acquire(args.data_dir, args.file)
        elif args.command == "prepare":
            report = pipeline.prepare(args.data_dir)
            result = {key: report[key] for key in ("source_rows", "accepted_rows", "excluded_rows", "processed_sha256")}
        else:
            url = Settings().database_url
            if url is None:
                raise pipeline.DatasetError("Set DATABASE_URL to the authorized PostgreSQL operator DSN.")
            if args.command == "load":
                result = database.load(url.get_secret_value(), args.data_dir, args.organization_id)
            else:
                result = database.export(url.get_secret_value(), args.data_dir, args.import_id)
    except pipeline.DatasetError as error:
        print(json.dumps({"event": f"{args.command}_failed", "message": str(error)}), file=sys.stderr)
        return 1
    except psycopg.Error as error:
        code = error.sqlstate or "connection_error"
        print(json.dumps({"event": f"{args.command}_failed", "sqlstate": code}), file=sys.stderr)
        return 1
    except (OSError, UnicodeError, ValueError, KeyError) as error:
        print(json.dumps({"event": f"{args.command}_failed", "error_type": type(error).__name__}), file=sys.stderr)
        return 1

    print(json.dumps({"event": f"dataset_{args.command}", **result}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
