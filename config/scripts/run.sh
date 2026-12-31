#!/usr/bin/env bash
# Runs the engine on this computer with test data in tmp/dev (settings: apps/backend/.env.example).
set -euo pipefail
cd "$(dirname "$0")/../.."
export DKBT_DATA_DIR="${DKBT_DATA_DIR:-$PWD/tmp/dev}" DKBT_PORT="${DKBT_PORT:-5000}" DKBT_BUILD="${DKBT_BUILD:-debug}"
mkdir -p "$DKBT_DATA_DIR"
echo "engine on http://127.0.0.1:$DKBT_PORT, data in $DKBT_DATA_DIR, stop with Ctrl+C"
exec "${VENV:-.venv}/bin/python" apps/backend/run_dev.py
