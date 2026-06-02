from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated

import typer
from rich import print

from research_taste_agent.agent import build_grounded_response
from research_taste_agent.intake import SourceIntake
from research_taste_agent.retrieval import LocalCorpusIndex
from research_taste_agent.source_registry import SourceRegistry
from research_taste_agent.storage import DataStore
from research_taste_agent.sufficiency import classify_request, decide_sufficiency
from research_taste_agent.tracing import TraceLogger

app = typer.Typer(no_args_is_help=True)


def _store() -> DataStore:
    return DataStore(Path(os.environ.get("RTA_DATA_DIR", ".rta")))


@app.command("ingest-note")
def ingest_note(
    workspace: Annotated[str, typer.Option("--workspace")],
    path: Annotated[Path, typer.Option("--path")],
) -> None:
    store = _store()
    intake = SourceIntake(SourceRegistry(store))
    index = LocalCorpusIndex(store)
    traces = TraceLogger(store)
    record, chunks = intake.ingest_note(workspace_id=workspace, path=path)
    index.upsert_chunks(workspace, chunks)
    traces.log(
        workspace_id=workspace,
        event_type="source_ingested",
        payload={"source_id": record.source_id, "chunk_count": len(chunks)},
    )
    print(f"Ingested {record.source_id}: {record.title} ({len(chunks)} chunks)")


@app.command("ingest-url")
def ingest_url(
    workspace: Annotated[str, typer.Option("--workspace")],
    url: Annotated[str, typer.Option("--url")],
) -> None:
    store = _store()
    intake = SourceIntake(SourceRegistry(store))
    index = LocalCorpusIndex(store)
    traces = TraceLogger(store)
    record, chunks = intake.ingest_exact_url(workspace_id=workspace, url=url)
    index.upsert_chunks(workspace, chunks)
    traces.log(
        workspace_id=workspace,
        event_type="source_ingested",
        payload={"source_id": record.source_id, "chunk_count": len(chunks)},
    )
    print(f"Ingested {record.source_id}: {record.title} ({len(chunks)} chunks)")


@app.command("ask")
def ask(
    question: str,
    workspace: Annotated[str, typer.Option("--workspace")],
) -> None:
    store = _store()
    index = LocalCorpusIndex(store)
    traces = TraceLogger(store)
    evidence_need = classify_request(question)
    results = index.search(workspace, question, max_results=6)
    decision = decide_sufficiency(
        request=question,
        evidence_need=evidence_need,
        results=results,
        corpus_is_stale=False,
    )
    response = build_grounded_response(
        request=question,
        evidence_need=evidence_need,
        sufficiency_state=decision.state,
        results=results,
        missing_materials=decision.missing_materials,
    )
    traces.log(
        workspace_id=workspace,
        event_type="ask_response",
        payload={
            "evidence_need": evidence_need.value,
            "sufficiency_state": decision.state.value,
            "source_ids": response.corpus_used,
            "claim_count": len(response.claims),
        },
    )
    print(response.grounded_conclusion)
    if response.evidence_limits:
        print("Evidence limits:")
        for limit in response.evidence_limits:
            print(f"- {limit}")
    if response.model_prior_background:
        print(response.model_prior_background)
    print(response.decision_prompt)
