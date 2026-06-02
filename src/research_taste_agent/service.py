from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from research_taste_agent.agent import build_grounded_response
from research_taste_agent.guardrails import review_tutor_output
from research_taste_agent.intake import SourceIntake
from research_taste_agent.models import (
    CorpusSearchResult,
    EvidenceNeed,
    SourceRecord,
    SufficiencyDecision,
    TutorResponse,
)
from research_taste_agent.retrieval import LocalCorpusIndex
from research_taste_agent.source_registry import SourceRegistry
from research_taste_agent.storage import DataStore
from research_taste_agent.sufficiency import classify_request, decide_sufficiency
from research_taste_agent.tracing import TraceLogger

load_dotenv()


@dataclass(frozen=True)
class IngestSummary:
    source: SourceRecord
    chunk_count: int


@dataclass(frozen=True)
class AskResult:
    answer: str
    response: TutorResponse
    evidence_need: EvidenceNeed
    sufficiency: SufficiencyDecision
    results: list[CorpusSearchResult]
    used_openai: bool


class ResearchTasteService:
    def __init__(self, data_dir: Path | str, workspace_id: str, model: str | None = None) -> None:
        self.workspace_id = workspace_id
        self.model = model or os.environ.get("RTA_MODEL", "gpt-5.1")
        self.store = DataStore(data_dir)
        self.registry = SourceRegistry(self.store)
        self.intake = SourceIntake(self.registry)
        self.index = LocalCorpusIndex(self.store)
        self.traces = TraceLogger(self.store)

    def ingest_pdfs(self, paths: list[Path]) -> list[IngestSummary]:
        summaries: list[IngestSummary] = []
        for path in paths:
            record, chunks = self.intake.ingest_pdf(workspace_id=self.workspace_id, path=path)
            self.index.upsert_chunks(self.workspace_id, chunks)
            summaries.append(IngestSummary(source=record, chunk_count=len(chunks)))
            self.traces.log(
                workspace_id=self.workspace_id,
                event_type="source_ingested",
                payload={
                    "source_id": record.source_id,
                    "source_type": record.source_type.value,
                    "chunk_count": len(chunks),
                    "quality_flags": record.quality_flags,
                },
            )
        return summaries

    def ingest_note(self, path: Path) -> IngestSummary:
        record, chunks = self.intake.ingest_note(workspace_id=self.workspace_id, path=path)
        self.index.upsert_chunks(self.workspace_id, chunks)
        self.traces.log(
            workspace_id=self.workspace_id,
            event_type="source_ingested",
            payload={
                "source_id": record.source_id,
                "source_type": record.source_type.value,
                "chunk_count": len(chunks),
                "quality_flags": record.quality_flags,
            },
        )
        return IngestSummary(source=record, chunk_count=len(chunks))

    def ask(self, question: str) -> AskResult:
        evidence_need = classify_request(question)
        results = self.index.search(self.workspace_id, question, max_results=8)
        decision = decide_sufficiency(
            request=question,
            evidence_need=evidence_need,
            results=results,
            corpus_is_stale=evidence_need == EvidenceNeed.RECENCY_SENSITIVE,
        )
        response = build_grounded_response(
            request=question,
            evidence_need=evidence_need,
            sufficiency_state=decision.state,
            results=results,
            missing_materials=decision.missing_materials,
        )
        answer, used_openai = self._answer_with_openai(question, response, decision, results)
        guardrail = review_tutor_output(response)
        self.traces.log(
            workspace_id=self.workspace_id,
            event_type="ask_response",
            payload={
                "evidence_need": evidence_need.value,
                "sufficiency_state": decision.state.value,
                "source_ids": response.corpus_used,
                "claim_count": len(response.claims),
                "used_openai": used_openai,
                "guardrail_passed": guardrail.passed,
            },
        )
        return AskResult(
            answer=answer,
            response=response,
            evidence_need=evidence_need,
            sufficiency=decision,
            results=results,
            used_openai=used_openai,
        )

    def source_status(self) -> str:
        sources = self.registry.list_sources(self.workspace_id)
        chunks = self.index.list_chunks(self.workspace_id)
        if not sources:
            return "No PDFs indexed yet. Upload one or more PDFs to start."
        lines = [f"Indexed {len(sources)} source(s), {len(chunks)} chunk(s)."]
        for source in sources:
            flags = f" | flags: {', '.join(source.quality_flags)}" if source.quality_flags else ""
            lines.append(f"- {source.source_id}: {source.title}{flags}")
        return "\n".join(lines)

    def capabilities(self) -> str:
        key_state = "enabled" if os.environ.get("OPENAI_API_KEY") else "not configured"
        return "\n".join(
            [
                f"Model: {self.model} | OpenAI calls: {key_state}",
                "Can ingest multiple PDFs and preserve source IDs, pages, chunks, and parse flags.",
                "Can answer questions from the indexed user corpus with source labels.",
                "Can critique evidence sufficiency, missing baselines, and result-claim strength.",
                "Does not do live web search or autonomous literature discovery in V1.",
            ]
        )

    def _answer_with_openai(
        self,
        question: str,
        response: TutorResponse,
        decision: SufficiencyDecision,
        results: list[CorpusSearchResult],
    ) -> tuple[str, bool]:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            return format_tutor_response(response), False
        try:
            client = OpenAI(api_key=api_key)
            completion = client.responses.create(
                model=self.model,
                input=[
                    {
                        "role": "system",
                        "content": (
                            "You are a research taste tutor. Use only the supplied corpus "
                            "snippets as evidence. Label model-prior background explicitly. "
                            "Do not choose the user's final research direction or final claim. "
                            "Give critique, bounded conclusions, and a discriminating question."
                        ),
                    },
                    {
                        "role": "user",
                        "content": _build_openai_prompt(question, decision, results, response),
                    },
                ],
            )
            text = completion.output_text.strip()
            return text or format_tutor_response(response), bool(text)
        except Exception as exc:
            self.traces.log(
                workspace_id=self.workspace_id,
                event_type="openai_error",
                payload={"model": self.model, "error": str(exc)},
            )
            return (
                format_tutor_response(response)
                + "\n\nOpenAI generation failed, so this is the deterministic fallback.",
                False,
            )


def format_tutor_response(response: TutorResponse) -> str:
    sections = [response.grounded_conclusion]
    if response.evidence_limits:
        limits = "\n".join(f"- {item}" for item in response.evidence_limits)
        sections.append(f"Evidence limits:\n{limits}")
    if response.model_prior_background:
        sections.append(response.model_prior_background)
    sections.append(response.decision_prompt)
    return "\n\n".join(sections)


def _build_openai_prompt(
    question: str,
    decision: SufficiencyDecision,
    results: list[CorpusSearchResult],
    response: TutorResponse,
) -> str:
    snippets = "\n\n".join(
        f"[{result.chunk.citation_label} | {result.chunk.chunk_id}]\n{result.chunk.text}"
        for result in results[:8]
    )
    if not snippets:
        snippets = "No matching corpus snippets were retrieved."
    return f"""User question:
{question}

Evidence need: {decision.evidence_need.value}
Sufficiency: {decision.state.value}
Missing materials: {', '.join(decision.missing_materials) or 'none'}

Retrieved user-corpus snippets:
{snippets}

Deterministic grounding frame:
Corpus used: {', '.join(response.corpus_used) or 'none'}
Grounded conclusion: {response.grounded_conclusion}
Evidence limits: {', '.join(response.evidence_limits) or 'none'}

Write a concise chat answer with:
1. Corpus used
2. Grounded answer
3. Evidence limits or missing uploads
4. One discriminating research-taste question
"""
