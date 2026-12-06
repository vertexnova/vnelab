#!/usr/bin/env bash
# Lint, format check, and tests. Same steps as CI, minus the Arduino compile.
set -euo pipefail
cd "$(dirname "$0")/.."
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
