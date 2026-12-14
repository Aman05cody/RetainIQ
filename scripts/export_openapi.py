"""Export the default, credential-free OpenAPI contract from the repository root."""

import json
from pathlib import Path

from retainiq.core.config import Settings
from retainiq.main import create_app


if __name__ == "__main__":
    file = Path(__file__).resolve().parents[1] / "docs/openapi-v1.json"
    contract = create_app(Settings(_env_file=None)).openapi()
    file.write_text(
        json.dumps(contract, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
