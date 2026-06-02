from typer.testing import CliRunner

from research_taste_agent.cli import app


def test_cli_ingest_note_and_ask(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("RTA_DATA_DIR", str(tmp_path))
    runner = CliRunner()

    ingest_result = runner.invoke(
        app,
        [
            "ingest-note",
            "--workspace",
            "demo",
            "--path",
            "tests/fixtures/sample_note.md",
        ],
    )
    ask_result = runner.invoke(
        app,
        [
            "ask",
            "--workspace",
            "demo",
            "Which baseline rules out hallucinated citations?",
        ],
    )

    assert ingest_result.exit_code == 0
    assert "U1" in ingest_result.stdout
    assert ask_result.exit_code == 0
    assert (
        "bounded evidence" in ask_result.stdout
        or "does not contain evidence" in ask_result.stdout
    )
    assert (tmp_path / "demo" / "traces.jsonl").exists()
