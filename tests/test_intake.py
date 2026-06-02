from pathlib import Path

from research_taste_agent.intake import SourceIntake
from research_taste_agent.models import SourceType
from research_taste_agent.source_registry import SourceRegistry
from research_taste_agent.storage import DataStore


def build_intake(tmp_path) -> SourceIntake:
    return SourceIntake(SourceRegistry(DataStore(tmp_path)))


def test_ingest_note_extracts_heading_blocks(tmp_path) -> None:
    intake = build_intake(tmp_path)
    path = Path("tests/fixtures/sample_note.md")

    record, chunks = intake.ingest_note(workspace_id="demo", path=path)

    assert record.source_type == SourceType.NOTE
    assert record.source_id == "U1"
    assert any("Hypothesis" in chunk.heading_path for chunk in chunks)
    assert any("hallucinate citations" in chunk.text for chunk in chunks)


def test_ingest_exact_file_url_does_not_search(tmp_path) -> None:
    intake = build_intake(tmp_path)
    path = Path("tests/fixtures/sample_blog.html").resolve()

    record, chunks = intake.ingest_exact_url(workspace_id="demo", url=f"file://{path}")

    assert record.source_type == SourceType.LINK
    assert record.original_uri.startswith("file://")
    assert record.metadata["capture_mode"] == "exact_url_only"
    assert any("simpler explanation" in chunk.text for chunk in chunks)


def test_blocked_url_records_blocked_status(tmp_path) -> None:
    intake = build_intake(tmp_path)

    record, chunks = intake.record_blocked_url(
        workspace_id="demo",
        url="https://blocked.example.test/post",
        reason="403 Forbidden",
    )

    assert record.capture_status == "blocked"
    assert record.quality_flags == ["url_capture_blocked: 403 Forbidden"]
    assert chunks == []
