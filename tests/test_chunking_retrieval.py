from research_taste_agent.models import CorpusChunk
from research_taste_agent.retrieval import LocalCorpusIndex
from research_taste_agent.storage import DataStore


def test_local_retrieval_returns_only_workspace_chunks(tmp_path) -> None:
    index = LocalCorpusIndex(DataStore(tmp_path))
    demo_chunk = CorpusChunk(
        workspace_id="demo",
        source_id="U1",
        chunk_id="U1:c1",
        text="A baseline rules out the simpler explanation.",
        title="Note",
        heading_path=["Evaluation"],
        char_start=0,
        char_end=45,
        extraction_confidence=0.9,
    )
    other_chunk = demo_chunk.model_copy(
        update={"workspace_id": "other", "chunk_id": "U1:c1", "text": "Unrelated workspace"}
    )

    index.upsert_chunks("demo", [demo_chunk])
    index.upsert_chunks("other", [other_chunk])
    results = index.search("demo", "which baseline rules out simpler explanation", max_results=3)

    assert [result.chunk.workspace_id for result in results] == ["demo"]
    assert results[0].chunk.chunk_id == "U1:c1"
    assert results[0].support_relation == "contextualizes"


def test_retrieval_empty_corpus_returns_empty_list(tmp_path) -> None:
    index = LocalCorpusIndex(DataStore(tmp_path))

    assert index.search("demo", "anything", max_results=3) == []
