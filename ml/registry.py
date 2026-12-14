"""Immutable, checksum-verified local model bundles."""

import json
import re
from pathlib import Path

import joblib

from retainiq.data.pipeline import sha256, write_json

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / "artifacts" / "retainiq-ml"


def finalize(staged, registry, version):
    target = registry / version
    if target.exists():
        raise FileExistsError(f"Registry version already exists: {version}")
    files = {path.relative_to(staged).as_posix(): sha256(path)
             for path in sorted(staged.rglob("*")) if path.is_file()}
    write_json(staged / "manifest.json", {"version": version, "sha256_by_file": files})
    staged.rename(target)
    return target


def load_bundle(registry: Path, version: str):
    """Only use an already trusted operator-owned local registry."""
    if not re.fullmatch(r"[0-9a-f]{16}", version):
        raise ValueError("Invalid model version.")
    folder = registry / version
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest["version"] != version or "bundle.joblib" not in manifest["sha256_by_file"]:
        raise ValueError("Registry manifest does not describe this model bundle.")
    for relative, digest in manifest["sha256_by_file"].items():
        path = folder / relative
        if not path.resolve().is_relative_to(folder.resolve()) or not path.is_file() or sha256(path) != digest:
            raise ValueError("A registry artifact failed integrity verification.")
    bundle = joblib.load(folder / "bundle.joblib")
    if bundle["version"] != version:
        raise ValueError("Bundle version differs from registry version.")
    return bundle
