from __future__ import annotations

from agents import Agent, GuardrailFunctionOutput, ModelSettings, function_tool, output_guardrail

from research_taste_agent.guardrails import review_tutor_output
from research_taste_agent.models import (
    ClaimLedgerEntry,
    CorpusSearchResult,
    EvidenceNeed,
    GuardrailDecision,
    ProvenanceLabel,
    SufficiencyState,
    TutorResponse,
)

TUTOR_INSTRUCTIONS = """You are a research taste tutor.
Use only the user's indexed corpus as evidence unless explicitly labeling model-prior background.
Teach through critique, missing-evidence asks, and discriminating questions.
Do not choose the user's final research direction, final citation, final claim, or hidden target
answer.
If the corpus is insufficient or stale, say so and ask for specific material.
"""


def build_grounded_response(
    *,
    request: str,
    evidence_need: EvidenceNeed,
    sufficiency_state: SufficiencyState,
    results: list[CorpusSearchResult],
    missing_materials: list[str],
) -> TutorResponse:
    if sufficiency_state == SufficiencyState.STALE_OR_RECENCY_SENSITIVE:
        return TutorResponse(
            corpus_used=[],
            grounded_conclusion=(
                "Your uploaded corpus cannot establish the latest state for this question."
            ),
            evidence_limits=missing_materials,
            model_prior_background=(
                "Model-prior background: you can still evaluate whether a result is credible by "
                "checking baselines, controls, dataset match, and uncertainty."
            ),
            decision_prompt=(
                "Which recent paper, benchmark table, or exact link should be added first?"
            ),
            claims=[
                ClaimLedgerEntry(
                    claim="The corpus cannot establish the latest state.",
                    label=ProvenanceLabel.UNVERIFIED,
                    source_refs=[],
                )
            ],
        )

    corpus_used = sorted({result.chunk.source_id for result in results})
    source_refs = [result.chunk.chunk_id for result in results]
    if not results:
        return TutorResponse(
            corpus_used=[],
            grounded_conclusion="The indexed corpus does not contain evidence for this request.",
            evidence_limits=missing_materials,
            model_prior_background=(
                "Model-prior background: ask for the paper, method section, result table, or "
                "baseline that directly bears on the claim."
            ),
            decision_prompt="What source should we add before making the empirical claim?",
            claims=[],
        )

    citation_labels = "; ".join(result.chunk.citation_label for result in results[:3])
    return TutorResponse(
        corpus_used=corpus_used,
        grounded_conclusion=(
            f"The corpus gives bounded evidence relevant to '{request}' in {citation_labels}."
        ),
        evidence_limits=missing_materials,
        model_prior_background=None,
        decision_prompt="Which baseline or alternative explanation does this evidence rule out?",
        claims=[
            ClaimLedgerEntry(
                claim=f"The corpus contains evidence relevant to {evidence_need.value}.",
                label=ProvenanceLabel.CORPUS_SUPPORTED,
                source_refs=source_refs,
            )
        ],
    )


@function_tool
def search_user_corpus(query: str, workspace_id: str, max_results: int = 6) -> str:
    """Search the app-owned user corpus.

    The implementation is injected by the application service.
    """
    raise RuntimeError(
        "search_user_corpus must be bound by the application service: "
        f"{workspace_id=} {query=} {max_results=}"
    )


@output_guardrail
async def teaching_output_guardrail(ctx, agent, output: TutorResponse):
    del ctx, agent
    decision: GuardrailDecision = review_tutor_output(output)
    return GuardrailFunctionOutput(
        tripwire_triggered=not decision.passed,
        output_info=decision.model_dump(mode="json"),
    )


def create_tutor_agent(model: str) -> Agent:
    return Agent(
        name="Research Taste Tutor",
        instructions=TUTOR_INSTRUCTIONS,
        model=model,
        model_settings=ModelSettings(temperature=0.2),
        tools=[search_user_corpus],
        output_type=TutorResponse,
        output_guardrails=[teaching_output_guardrail],
    )
