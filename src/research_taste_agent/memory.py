from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from research_taste_agent.models import ProjectMemoryRecord
from research_taste_agent.storage import DataStore


class ProjectMemory:
    def __init__(self, store: DataStore) -> None:
        self.store = store

    def add(
        self, *, workspace_id: str, kind: str, text: str, source_ids: list[str]
    ) -> ProjectMemoryRecord:
        record = ProjectMemoryRecord(
            workspace_id=workspace_id,
            memory_id=f"mem_{uuid4().hex[:12]}",
            kind=kind,  # type: ignore[arg-type]
            text=text,
            source_ids=source_ids,
            created_at=datetime.now(UTC).isoformat(),
        )
        raw_records = [item.model_dump(mode="json") for item in self.list(workspace_id)]
        raw_records.append(record.model_dump(mode="json"))
        self.store.write_json(workspace_id, "memory.json", raw_records)
        return record

    def list(self, workspace_id: str) -> list[ProjectMemoryRecord]:
        raw_records = self.store.read_json(workspace_id, "memory.json", [])
        return [ProjectMemoryRecord.model_validate(item) for item in raw_records]
