from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any

import gradio as gr
from dotenv import load_dotenv

from research_taste_agent.service import ResearchTasteService

load_dotenv()

CSS = """
.gradio-container {
  max-width: 1180px !important;
}
#capabilities textarea, #sources textarea {
  font-size: 13px;
}
"""


def _service() -> ResearchTasteService:
    data_dir = Path(os.environ.get("RTA_DATA_DIR", ".rta"))
    workspace_id = os.environ.get("RTA_WORKSPACE", "local-ui")
    model = os.environ.get("RTA_MODEL", "gpt-5.1")
    return ResearchTasteService(data_dir=data_dir, workspace_id=workspace_id, model=model)


def _coerce_paths(files: Any) -> list[Path]:
    if files is None:
        return []
    if not isinstance(files, list):
        files = [files]
    paths: list[Path] = []
    for file in files:
        if isinstance(file, str):
            paths.append(Path(file))
        elif hasattr(file, "path"):
            paths.append(Path(file.path))
        elif hasattr(file, "name"):
            paths.append(Path(file.name))
    return paths


def upload_pdfs(files: Any) -> tuple[str, str]:
    paths = _coerce_paths(files)
    if not paths:
        service = _service()
        return "Upload at least one PDF.", service.source_status()
    service = _service()
    pdf_paths = [path for path in paths if path.suffix.lower() == ".pdf"]
    skipped = [path.name for path in paths if path.suffix.lower() != ".pdf"]
    summaries = service.ingest_pdfs(pdf_paths)
    lines = [
        f"Indexed {summary.source.source_id}: {summary.source.title} ({summary.chunk_count} chunks)"
        for summary in summaries
    ]
    if skipped:
        lines.append(f"Skipped non-PDF upload(s): {', '.join(skipped)}")
    return "\n".join(lines) or "No PDFs were indexed.", service.source_status()


def chat(message: str, history: list[dict[str, str]] | None) -> tuple[list[dict[str, str]], str]:
    service = _service()
    if not message.strip():
        return history or [], ""
    result = service.ask(message.strip())
    suffix = "\n\n---\n" + (
        f"Used OpenAI model `{service.model}`."
        if result.used_openai
        else "Used deterministic fallback; set `OPENAI_API_KEY` in `.env` for model generation."
    )
    history = (history or []) + [
        {"role": "user", "content": message},
        {"role": "assistant", "content": result.answer + suffix},
    ]
    return history, ""


def clear_workspace() -> tuple[list[dict[str, str]], str, str]:
    service = _service()
    workspace_dir = service.store.workspace_dir(service.workspace_id)
    for path in workspace_dir.glob("*"):
        if path.is_file():
            path.unlink()
        elif path.is_dir():
            for child in sorted(path.rglob("*"), reverse=True):
                if child.is_file():
                    child.unlink()
                elif child.is_dir():
                    child.rmdir()
            path.rmdir()
    return [], "Workspace cleared.", _service().source_status()


def build_ui() -> gr.Blocks:
    service = _service()
    with gr.Blocks(title="Research Taste Agent") as demo:
        gr.Markdown("# Research Taste Agent")
        with gr.Row():
            with gr.Column(scale=2, min_width=340):
                chatbot = gr.Chatbot(
                    value=[],
                    height=560,
                    label="Research Taste Tutor",
                    placeholder=(
                        "Upload PDFs, then ask for critique, synthesis, or result analysis."
                    ),
                )
                with gr.Row():
                    message = gr.Textbox(
                        placeholder="Ask about the uploaded corpus...",
                        label="Message",
                        lines=2,
                        scale=5,
                    )
                    send = gr.Button("Send", variant="primary", scale=1)
            with gr.Column(scale=1, min_width=300):
                files = gr.File(
                    label="Upload PDFs",
                    file_count="multiple",
                    file_types=[".pdf"],
                    type="filepath",
                )
                upload = gr.Button("Index PDFs", variant="primary")
                upload_status = gr.Textbox(label="Upload Status", lines=5, interactive=False)
                sources = gr.Textbox(
                    label="Indexed Sources",
                    value=service.source_status(),
                    lines=8,
                    interactive=False,
                    elem_id="sources",
                )
                gr.Textbox(
                    label="Current Capabilities",
                    value=service.capabilities(),
                    lines=7,
                    interactive=False,
                    elem_id="capabilities",
                )
                clear = gr.Button("Clear Workspace", variant="secondary")

        send.click(chat, inputs=[message, chatbot], outputs=[chatbot, message])
        message.submit(chat, inputs=[message, chatbot], outputs=[chatbot, message])
        upload.click(upload_pdfs, inputs=files, outputs=[upload_status, sources])
        clear.click(clear_workspace, outputs=[chatbot, upload_status, sources])
    return demo


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "7860")))
    args = parser.parse_args()
    build_ui().launch(server_name=args.host, server_port=args.port, css=CSS)


if __name__ == "__main__":
    main()
