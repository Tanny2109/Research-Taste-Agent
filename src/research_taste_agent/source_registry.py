from __future__ import annotations

import hashlib
from datetime import UTC, datetime

from research_taste_agent.models import SourceRecord, SourceType
from research_taste_agent.storage import DataStore

PREFIX_BY_TYPE = {
    SourceType.PDF: "P",
    SourceType.BLOG: "B",
    SourceType.LINK: "L",
    SourceType.NOTE: "U",
}


class SourceRegistry:
    def __init__(self, store: DataStore) -> None:
        self.store = store

    def register_source(
        self,
        *,
        workspace_id: str,
        source_type: SourceType,
        title: str,
        original_uri: str,
        content: bytes,
        metadata: dict,
        quality_flags: list[str],
        capture_status: str = "captured",
    ) -> SourceRecord:
        content_hash = hashlib.sha256(content).hexdigest()
        sources = self.list_sources(workspace_id)
        for source in sources:
            if source.content_hash == content_hash and source.source_type == source_type:
                return source

        source_id = self._next_source_id(source_type, sources)
        artifact_dir = self.store.workspace_dir(workspace_id) / "sources"
        artifact_dir.mkdir(parents=True, exist_ok=True)
        (artifact_dir / f"{source_id}.bin").write_bytes(content)

        record = SourceRecord(
            workspace_id=workspace_id,
            source_id=source_id,
            source_type=source_type,
            title=title,
            original_uri=original_uri,
            content_hash=content_hash,
            created_at=datetime.now(UTC).isoformat(),
            metadata=metadata,
            quality_flags=quality_flags,
            capture_status=capture_status,  # type: ignore[arg-type]
        )
        all_records = [source.model_dump(mode="json") for source in sources] + [
            record.model_dump(mode="json")
        ]
        self.store.write_json(workspace_id, "sources.json", all_records)
        return record

    def list_sources(self, workspace_id: str) -> list[SourceRecord]:
        raw_sources = self.store.read_json(workspace_id, "sources.json", [])
        return [SourceRecord.model_validate(item) for item in raw_sources]

    def get_source(self, workspace_id: str, source_id: str) -> SourceRecord:
        for source in self.list_sources(workspace_id):
            if source.source_id == source_id:
                return source
        raise KeyError(f"Unknown source_id {source_id!r} in workspace {workspace_id!r}")

    def _next_source_id(self, source_type: SourceType, sources: list[SourceRecord]) -> str:
        prefix = PREFIX_BY_TYPE[source_type]
        used_numbers = [
            int(source.source_id.removeprefix(prefix))
            for source in sources
            if source.source_id.startswith(prefix)
            and source.source_id.removeprefix(prefix).isdigit()
        ]
        return f"{prefix}{max(used_numbers, default=0) + 1}"
