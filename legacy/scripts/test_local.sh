#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
BASE="$(cd "$HERE/.." && pwd)"
if [ -x "$BASE/.venv/bin/python" ]; then
  ROOT="$BASE"
  TESTS="tests"
else
  ROOT="$(cd "$BASE/.." && pwd)"
  TESTS="legacy/tests"
fi
cd "$ROOT"
PY="$ROOT/.venv/bin/python"
if [ ! -x "$PY" ]; then
  PY="python3"
fi
exec "$PY" -m pytest "$TESTS" -q -m "not remote"
