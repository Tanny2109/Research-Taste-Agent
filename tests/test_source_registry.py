from research_taste_agent.models import SourceType
from research_taste_agent.source_registry import SourceRegistry
from research_taste_agent.storage import DataStore


def test_registry_assigns_type_prefixed_ids(tmp_path) -> None:
    store = DataStore(tmp_path)
    registry = SourceRegistry(store)

    first = registry.register_source(
        workspace_id="demo",
        source_type=SourceType.PDF,
        title="Paper One",
        original_uri="paper-one.pdf",
        content=b"paper text",
        metadata={"year": 2026},
        quality_flags=[],
    )
    second = registry.register_source(
        workspace_id="demo",
        source_type=SourceType.NOTE,
        title="My Note",
        original_uri="note.md",
        content=b"note text",
        metadata={},
        quality_flags=[],
    )

    assert first.source_id == "P1"
    assert second.source_id == "U1"
    assert registry.get_source("demo", "P1").title == "Paper One"
    assert (tmp_path / "demo" / "sources" / "P1.bin").exists()


def test_registry_reuses_existing_content_hash(tmp_path) -> None:
    store = DataStore(tmp_path)
    registry = SourceRegistry(store)

    first = registry.register_source(
        workspace_id="demo",
        source_type=SourceType.BLOG,
        title="Blog",
        original_uri="https://example.test/post",
        content=b"same content",
        metadata={},
        quality_flags=[],
    )
    second = registry.register_source(
        workspace_id="demo",
        source_type=SourceType.BLOG,
        title="Blog Duplicate",
        original_uri="https://example.test/post",
        content=b"same content",
        metadata={},
        quality_flags=[],
    )

    assert second.source_id == first.source_id
    assert len(registry.list_sources("demo")) == 1
