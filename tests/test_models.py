from research_taste_agent import __version__
from research_taste_agent.models import (
    ClaimLedgerEntry,
    CorpusChunk,
    EvidenceNeed,
    ProvenanceLabel,
    SourceRecord,
    SourceType,
    SufficiencyState,
)


def test_package_imports() -> None:
    assert isinstance(__version__, str)
    assert __version__


def test_source_record_keeps_provenance_fields() -> None:
    source = SourceRecord(
        workspace_id="demo",
        source_id="P1",
        source_type=SourceType.PDF,
        title="Ablating Taste",
        original_uri="paper.pdf",
        content_hash="abc123",
        created_at="2026-05-23T12:00:00Z",
        metadata={"authors": ["Researcher A"], "year": 2026},
        quality_flags=["missing_tables"],
    )

    assert source.source_id == "P1"
    assert source.metadata["year"] == 2026
    assert source.quality_flags == ["missing_tables"]


def test_chunk_requires_source_span() -> None:
    chunk = CorpusChunk(
        workspace_id="demo",
        source_id="P1",
        chunk_id="P1:c1",
        text="The ablation removes the retrieval module.",
        title="Ablating Taste",
        page=7,
        heading_path=["Results", "Ablations"],
        char_start=10,
        char_end=55,
        extraction_confidence=0.91,
    )

    assert chunk.citation_label == "P1, p. 7, Results > Ablations"


def test_ledger_entry_marks_required_citation() -> None:
    entry = ClaimLedgerEntry(
        claim="The ablation reduced accuracy.",
        label=ProvenanceLabel.CORPUS_SUPPORTED,
        source_refs=["P1:c1"],
    )

    assert entry.requires_citation is True


def test_enums_include_architecture_states() -> None:
    assert EvidenceNeed.RESULT_ANALYSIS.value == "result_analysis"
    assert SufficiencyState.STALE_OR_RECENCY_SENSITIVE.value == "stale_or_recency_sensitive"
