from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from research_taste_agent.models import TraceEvent
from research_taste_agent.storage import DataStore


class TraceLogger:
    def __init__(self, store: DataStore) -> None:
        self.store = store

    def log(self, *, workspace_id: str, event_type: str, payload: dict) -> TraceEvent:
        event = TraceEvent(
            trace_id=f"trace_{uuid4().hex[:12]}",
            workspace_id=workspace_id,
            event_type=event_type,
            created_at=datetime.now(UTC).isoformat(),
            payload=payload,
        )
        self.store.append_jsonl(workspace_id, "traces.jsonl", event.model_dump(mode="json"))
        return event

    def list(self, workspace_id: str) -> list[TraceEvent]:
        path = self.store.workspace_dir(workspace_id) / "traces.jsonl"
        if not path.exists():
            return []
        return [
            TraceEvent.model_validate_json(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
