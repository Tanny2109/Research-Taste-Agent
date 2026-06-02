from research_taste_agent.agent import build_grounded_response
from research_taste_agent.models import (
    CorpusChunk,
    CorpusSearchResult,
    EvidenceNeed,
    SufficiencyState,
)


def test_grounded_response_for_insufficient_corpus_asks_for_specific_material() -> None:
    response = build_grounded_response(
        request="What is the latest result?",
        evidence_need=EvidenceNeed.RECENCY_SENSITIVE,
        sufficiency_state=SufficiencyState.STALE_OR_RECENCY_SENSITIVE,
        results=[],
        missing_materials=["Upload recent papers or exact links."],
    )

    assert response.corpus_used == []
    assert "cannot establish the latest state" in response.grounded_conclusion
    assert response.evidence_limits == ["Upload recent papers or exact links."]
    assert "Model-prior background" in response.model_prior_background


def test_grounded_response_cites_retrieved_chunks() -> None:
    chunk = CorpusChunk(
        workspace_id="demo",
        source_id="U1",
        chunk_id="U1:c1",
        text="The baseline rules out a simpler explanation.",
        title="Note",
        heading_path=["Evaluation"],
        char_start=0,
        char_end=47,
        extraction_confidence=0.9,
    )
    result = CorpusSearchResult(
        chunk=chunk,
        score=1.0,
        relevance_reason="Matched baseline",
        support_relation="contextualizes",
    )

    response = build_grounded_response(
        request="What supports this result?",
        evidence_need=EvidenceNeed.RESULT_ANALYSIS,
        sufficiency_state=SufficiencyState.SUFFICIENT,
        results=[result],
        missing_materials=[],
    )

    assert response.corpus_used == ["U1"]
    assert response.claims[0].source_refs == ["U1:c1"]
    assert "Which baseline" in response.decision_prompt
