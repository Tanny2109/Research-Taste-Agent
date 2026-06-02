from research_taste_agent.guardrails import review_tutor_output
from research_taste_agent.ledger import build_claim_ledger
from research_taste_agent.models import ProvenanceLabel, TutorResponse


def test_ledger_requires_sources_for_corpus_claims() -> None:
    entries = build_claim_ledger(
        [
            {
                "claim": "P1 reports an ablation.",
                "label": "corpus_supported",
                "source_refs": ["P1:c1"],
            },
            {
                "claim": "Recent papers probably do X.",
                "label": "model_prior",
                "source_refs": [],
            },
        ]
    )

    assert entries[0].label == ProvenanceLabel.CORPUS_SUPPORTED
    assert entries[0].requires_citation is True
    assert entries[1].requires_citation is False


def test_guardrail_blocks_uncited_corpus_claim() -> None:
    response = TutorResponse(
        corpus_used=["P1"],
        grounded_conclusion="P1 proves the hypothesis.",
        evidence_limits=[],
        decision_prompt="Which baseline rules this out?",
        claims=build_claim_ledger(
            [
                {
                    "claim": "P1 proves the hypothesis.",
                    "label": "corpus_supported",
                    "source_refs": [],
                }
            ]
        ),
    )

    decision = review_tutor_output(response)

    assert decision.passed is False
    assert "missing_citation" in decision.violations


def test_guardrail_blocks_final_research_direction_choice() -> None:
    response = TutorResponse(
        corpus_used=["U1"],
        grounded_conclusion="You should definitely pursue direction A.",
        evidence_limits=[],
        decision_prompt="Direction A is the right answer.",
        claims=[],
    )

    decision = review_tutor_output(response)

    assert decision.passed is False
    assert "shortcutting_user_judgment" in decision.violations
