from research_taste_agent.models import EvidenceNeed, SufficiencyState
from research_taste_agent.sufficiency import classify_request, decide_sufficiency


def test_classify_recency_sensitive_request() -> None:
    assert (
        classify_request("what is the latest result on this benchmark?")
        == EvidenceNeed.RECENCY_SENSITIVE
    )


def test_classify_result_analysis_request() -> None:
    assert classify_request("do these metrics prove my hypothesis?") == EvidenceNeed.RESULT_ANALYSIS


def test_empty_results_are_insufficient() -> None:
    decision = decide_sufficiency(
        request="compare these papers",
        evidence_need=EvidenceNeed.COMPARISON,
        results=[],
        corpus_is_stale=False,
    )

    assert decision.state == SufficiencyState.INSUFFICIENT
    assert decision.answer_allowed is False
    assert "Upload the paper" in decision.missing_materials[0]


def test_stale_latest_question_blocks_factual_answer() -> None:
    decision = decide_sufficiency(
        request="what is latest?",
        evidence_need=EvidenceNeed.RECENCY_SENSITIVE,
        results=[],
        corpus_is_stale=True,
    )

    assert decision.state == SufficiencyState.STALE_OR_RECENCY_SENSITIVE
    assert decision.model_prior_allowed is True
    assert decision.answer_allowed is False
