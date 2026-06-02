from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field


class SourceType(StrEnum):
    PDF = "pdf"
    BLOG = "blog"
    LINK = "link"
    NOTE = "note"


class EvidenceNeed(StrEnum):
    EXPLANATION = "explanation"
    COMPARISON = "comparison"
    LITERATURE_SYNTHESIS = "literature_synthesis"
    RESULT_ANALYSIS = "result_analysis"
    RESEARCH_DIRECTION_CRITIQUE = "research_direction_critique"
    MISSING_PAPER_TRIAGE = "missing_paper_triage"
    RECENCY_SENSITIVE = "recency_sensitive"


class SufficiencyState(StrEnum):
    SUFFICIENT = "sufficient"
    PARTIAL = "partial"
    INSUFFICIENT = "insufficient"
    STALE_OR_RECENCY_SENSITIVE = "stale_or_recency_sensitive"


class ProvenanceLabel(StrEnum):
    CORPUS_SUPPORTED = "corpus_supported"
    INFERENCE_FROM_SOURCES = "inference_from_sources"
    USER_STATED = "user_stated"
    MODEL_PRIOR = "model_prior"
    UNVERIFIED = "unverified"


class SourceRecord(BaseModel):
    workspace_id: str
    source_id: str
    source_type: SourceType
    title: str
    original_uri: str
    content_hash: str
    created_at: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    quality_flags: list[str] = Field(default_factory=list)
    capture_status: Literal["captured", "blocked", "parse_failed"] = "captured"


class CorpusChunk(BaseModel):
    workspace_id: str
    source_id: str
    chunk_id: str
    text: str
    title: str
    page: int | None = None
    heading_path: list[str] = Field(default_factory=list)
    char_start: int
    char_end: int
    extraction_confidence: float = Field(ge=0, le=1)

    @property
    def citation_label(self) -> str:
        parts = [self.source_id]
        if self.page is not None:
            parts.append(f"p. {self.page}")
        if self.heading_path:
            parts.append(" > ".join(self.heading_path))
        return ", ".join(parts)


class CorpusSearchResult(BaseModel):
    chunk: CorpusChunk
    score: float
    relevance_reason: str
    support_relation: Literal["supports", "contradicts", "contextualizes"]


class ClaimLedgerEntry(BaseModel):
    claim: str
    label: ProvenanceLabel
    source_refs: list[str] = Field(default_factory=list)
    notes: str = ""

    @property
    def requires_citation(self) -> bool:
        return self.label in {
            ProvenanceLabel.CORPUS_SUPPORTED,
            ProvenanceLabel.INFERENCE_FROM_SOURCES,
        }


class SufficiencyDecision(BaseModel):
    evidence_need: EvidenceNeed
    state: SufficiencyState
    answer_allowed: bool
    missing_materials: list[str] = Field(default_factory=list)
    model_prior_allowed: bool = False
    rationale: str


class GuardrailDecision(BaseModel):
    passed: bool
    violations: list[str] = Field(default_factory=list)
    revision_instructions: list[str] = Field(default_factory=list)


class TutorResponse(BaseModel):
    corpus_used: list[str] = Field(default_factory=list)
    grounded_conclusion: str
    evidence_limits: list[str] = Field(default_factory=list)
    model_prior_background: str | None = None
    decision_prompt: str
    claims: list[ClaimLedgerEntry] = Field(default_factory=list)


class ProjectMemoryRecord(BaseModel):
    workspace_id: str
    memory_id: str
    kind: Literal["goal", "hypothesis", "critique", "missing_material", "preference"]
    text: str
    source_ids: list[str] = Field(default_factory=list)
    created_at: str


class TraceEvent(BaseModel):
    trace_id: str
    workspace_id: str
    event_type: str
    created_at: str
    payload: dict[str, Any] = Field(default_factory=dict)
