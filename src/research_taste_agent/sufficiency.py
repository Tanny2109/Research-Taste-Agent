from __future__ import annotations

from research_taste_agent.models import (
    CorpusSearchResult,
    EvidenceNeed,
    SufficiencyDecision,
    SufficiencyState,
)


def classify_request(request: str) -> EvidenceNeed:
    text = request.lower()
    if any(word in text for word in ["latest", "state of the art", "sota", "recent"]):
        return EvidenceNeed.RECENCY_SENSITIVE
    if any(word in text for word in ["metric", "result", "baseline", "hypothesis", "prove"]):
        return EvidenceNeed.RESULT_ANALYSIS
    if any(word in text for word in ["compare", "versus", "vs", "better than"]):
        return EvidenceNeed.COMPARISON
    if any(word in text for word in ["which paper", "missing paper", "citation"]):
        return EvidenceNeed.MISSING_PAPER_TRIAGE
    if any(word in text for word in ["direction", "idea", "project", "research agenda"]):
        return EvidenceNeed.RESEARCH_DIRECTION_CRITIQUE
    if any(word in text for word in ["literature", "synthesize", "theme"]):
        return EvidenceNeed.LITERATURE_SYNTHESIS
    return EvidenceNeed.EXPLANATION


def decide_sufficiency(
    *,
    request: str,
    evidence_need: EvidenceNeed,
    results: list[CorpusSearchResult],
    corpus_is_stale: bool,
) -> SufficiencyDecision:
    del request
    if evidence_need == EvidenceNeed.RECENCY_SENSITIVE and corpus_is_stale:
        return SufficiencyDecision(
            evidence_need=evidence_need,
            state=SufficiencyState.STALE_OR_RECENCY_SENSITIVE,
            answer_allowed=False,
            missing_materials=[
                "Upload recent papers, benchmark tables, or exact links if you want a "
                "latest-state answer."
            ],
            model_prior_allowed=True,
            rationale=(
                "The request asks for latest-state information, but the corpus cannot "
                "establish recency."
            ),
        )
    if not results:
        return SufficiencyDecision(
            evidence_need=evidence_need,
            state=SufficiencyState.INSUFFICIENT,
            answer_allowed=False,
            missing_materials=[
                "Upload the paper, blog, note, benchmark table, or result artifact that "
                "directly supports this question."
            ],
            model_prior_allowed=True,
            rationale="No indexed corpus chunks matched the request.",
        )
    if len(results) < 2 and evidence_need in {
        EvidenceNeed.COMPARISON,
        EvidenceNeed.LITERATURE_SYNTHESIS,
        EvidenceNeed.MISSING_PAPER_TRIAGE,
    }:
        return SufficiencyDecision(
            evidence_need=evidence_need,
            state=SufficiencyState.PARTIAL,
            answer_allowed=True,
            missing_materials=[
                "Upload the comparison paper, missing baseline, or source that gives the "
                "opposing result."
            ],
            model_prior_allowed=True,
            rationale="The corpus has some evidence but not enough for a balanced comparison.",
        )
    return SufficiencyDecision(
        evidence_need=evidence_need,
        state=SufficiencyState.SUFFICIENT,
        answer_allowed=True,
        missing_materials=[],
        model_prior_allowed=False,
        rationale="The corpus has enough matching evidence for a bounded answer.",
    )
