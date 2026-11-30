#!/bin/sh
PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
PYTHON_EXEC="$PROJECT_ROOT/.venv/bin/python"
if [ ! -x "$PYTHON_EXEC" ]; then PYTHON_EXEC=python3; fi
exec "$PYTHON_EXEC" "$PROJECT_ROOT/scripts/prompt-review.py" "$@"
