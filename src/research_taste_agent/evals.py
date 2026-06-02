from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_golden_cases(path: str | Path) -> list[dict[str, Any]]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]
