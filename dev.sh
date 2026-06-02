#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

export RTA_DATA_DIR="${RTA_DATA_DIR:-.rta}"
export RTA_WORKSPACE="${RTA_WORKSPACE:-local-ui}"
export RTA_MODEL="${RTA_MODEL:-gpt-5.1}"
export HOST="${HOST:-127.0.0.1}"
export PORT="${PORT:-7860}"

uv sync --extra dev
exec uv run python -m research_taste_agent.ui --host "$HOST" --port "$PORT"
