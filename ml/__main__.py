"""Local JSON inference and what-if command."""

import argparse
import json
from pathlib import Path

from ml.inference import InferenceService, InputError
from ml.registry import DEFAULT_REGISTRY


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--version", required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--changes", type=Path)
    parser.add_argument("--explain", action="store_true")
    args = parser.parse_args()
    service = InferenceService.from_registry(args.registry, args.version)
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    try:
        if args.changes:
            result = service.simulate(payload, json.loads(args.changes.read_text(encoding="utf-8")), args.explain)
        elif isinstance(payload, list):
            result = service.predict_batch(payload, args.explain)
        else:
            result = service.predict(payload, args.explain)
    except InputError as error:
        result = {"error": error.payload}
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
