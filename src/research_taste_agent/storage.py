from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class DataStore:
    def __init__(self, root: Path | str) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def workspace_dir(self, workspace_id: str) -> Path:
        path = self.root / workspace_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def read_json(self, workspace_id: str, name: str, default: Any) -> Any:
        path = self.workspace_dir(workspace_id) / name
        if not path.exists():
            return default
        return json.loads(path.read_text(encoding="utf-8"))

    def write_json(self, workspace_id: str, name: str, value: Any) -> None:
        path = self.workspace_dir(workspace_id) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, indent=2, sort_keys=True), encoding="utf-8")

    def append_jsonl(self, workspace_id: str, name: str, value: dict[str, Any]) -> None:
        path = self.workspace_dir(workspace_id) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(value, sort_keys=True) + "\n")
