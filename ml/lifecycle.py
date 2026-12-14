"""Inspect, approve and roll back local benchmark activation records."""

import argparse
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from ml.inference import InferenceService
from ml.registry import DEFAULT_REGISTRY, load_bundle
from retainiq.data.pipeline import sha256


def verify_candidate(registry, version):
    if not re.fullmatch(r"[0-9a-f]{16}", version):
        raise ValueError("Invalid model version.")
    folder = registry / version
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    expected = {"bundle.joblib", "report.json", "features.json", "example_input.json"}
    if not expected.issubset(manifest["sha256_by_file"]):
        raise ValueError("Manifest does not cover the lifecycle evidence.")
    bundle = load_bundle(registry, version)
    features = json.loads((folder / "features.json").read_text(encoding="utf-8"))
    report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    example = json.loads((folder / "example_input.json").read_text(encoding="utf-8"))
    prediction = InferenceService(bundle).predict(example)
    if "error" in prediction or prediction["model_version"] != version:
        raise ValueError("The verified artifact failed its representative inference.")
    return {
        "version": version,
        "bundle_sha256": sha256(folder / "bundle.joblib"),
        "feature_contract": {key: features[key] for key in ("inputs", "categories")},
        "source_sha256": report["lineage"]["source_sha256"],
        "split_sha256": report["lineage"]["sha256"],
        "configuration": report["configuration"],
        "validation": report["candidates"][report["selected"]]["validation"],
        "frozen_evaluation": report["test"],
    }


def promotion_checks(active, candidate):
    if any(active[key] != candidate[key] for key in ("feature_contract", "source_sha256", "split_sha256")):
        raise ValueError("Promotion requires the same input schema, dataset and benchmark split.")
    # These are review gates on the validation cohort. Held-out results stay descriptive.
    base, new = active["validation"], candidate["validation"]
    if new["ap"] < base["ap"] - 0.02 or new["brier"] > base["brier"] + 0.01:
        raise ValueError("Candidate misses the comparative AP or Brier guardrail.")


def commit(target, state):
    with NamedTemporaryFile(mode="w", encoding="utf-8", prefix=".activation-", dir=target.parent, delete=False) as f:
        staged = Path(f.name)
        json.dump(state, f, indent=2, sort_keys=True)
    try:
        staged.replace(target)
    finally:
        staged.unlink(missing_ok=True)


def review(registry, path, operation, version, reviewer, reason, expected):
    if not reviewer.strip() or not reason.strip():
        raise ValueError("Record a reviewer and the reason for the decision.")
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_suffix(path.suffix + ".lock")
    lock.mkdir()
    try:
        state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
            "active": None, "previous": None, "candidates": {}, "decisions": [],
        }
        active = state["active"]
        if active != expected:
            raise ValueError("The activation record changed. Recheck the expected active version.")
        if operation == "rollback":
            version = state["previous"]
        if not version:
            raise ValueError("Supply a candidate or restore an existing previous version.")
        receipt = verify_candidate(registry, version)
        if operation == "register":
            state["candidates"][version] = receipt
        else:
            if operation == "promote":
                registered = state["candidates"].get(version)
                if not registered or registered["bundle_sha256"] != receipt["bundle_sha256"]:
                    raise ValueError("Register the verified candidate before promoting it.")
                if active == version:
                    raise ValueError("This model is already active.")
                if active:
                    promotion_checks(verify_candidate(registry, active), receipt)
            state["previous"] = active
            state["active"] = version
        state["decisions"].append({
            "at": datetime.now(UTC).isoformat(),
            "operation": operation,
            "version": version,
            "reviewer": reviewer,
            "reason": reason,
        })
        commit(path, state)
        return {"active": state["active"], "previous": state["previous"], "decision": operation, "version": version}
    finally:
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("inspect", "register", "promote", "rollback"))
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--version")
    parser.add_argument("--state", type=Path)
    parser.add_argument("--expected-active")
    parser.add_argument("--reviewer")
    parser.add_argument("--reason")
    args = parser.parse_args()
    if args.operation == "inspect":
        if not args.version:
            parser.error("Inspect requires --version.")
        result = verify_candidate(args.registry, args.version)
    else:
        if not args.state or not args.reviewer or not args.reason:
            parser.error("A state path, reviewer and reason are required.")
        result = review(args.registry, args.state, args.operation, args.version,
                        args.reviewer, args.reason, args.expected_active)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
