from pathlib import Path

from research_taste_agent.service import ResearchTasteService


def test_service_ingests_note_and_answers_without_openai(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    service = ResearchTasteService(tmp_path, "demo")

    summary = service.ingest_note(path=Path("tests/fixtures/sample_note.md"))
    result = service.ask("Which baseline rules out hallucinated citations?")

    assert summary.source.source_id == "U1"
    assert result.used_openai is False
    assert "bounded evidence" in result.answer
    assert "U1" in service.source_status()


def test_capabilities_report_openai_state(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    service = ResearchTasteService(tmp_path, "demo", model="gpt-5.1")

    capabilities = service.capabilities()

    assert "Model: gpt-5.1" in capabilities
    assert "OpenAI calls: not configured" in capabilities
    assert "Does not do live web search" in capabilities
