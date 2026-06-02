from pathlib import Path

from research_taste_agent.ui import _coerce_paths, build_ui, upload_pdfs


def test_coerce_paths_handles_gradio_file_values() -> None:
    class Uploaded:
        path = "paper.pdf"

    assert _coerce_paths("one.pdf") == [Path("one.pdf")]
    assert _coerce_paths([Uploaded()]) == [Path("paper.pdf")]
    assert _coerce_paths(None) == []


def test_build_ui_returns_blocks() -> None:
    demo = build_ui()

    assert demo is not None


def test_upload_pdfs_empty_list(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("RTA_DATA_DIR", str(tmp_path))

    status, sources = upload_pdfs([])

    assert status == "Upload at least one PDF."
    assert "No PDFs indexed yet" in sources
