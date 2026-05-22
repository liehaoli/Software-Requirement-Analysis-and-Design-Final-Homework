from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_json_schema(path: str | Path) -> dict[str, Any]:
    schema_path = Path(path)
    with schema_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_model_schemas(models_dir: str | Path) -> dict[str, dict[str, Any]]:
    root = Path(models_dir)
    return {
        schema_path.stem: load_json_schema(schema_path)
        for schema_path in sorted(root.glob("*_schema.json"))
    }

