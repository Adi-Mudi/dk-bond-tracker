#!/usr/bin/env bash
# Runs the engine on this computer with test data in tmp/dev (settings: apps/backend/.env.example).
set -euo pipefail
cd "$(dirname "$0")/../.."
export DKBT_DATA_DIR="${DKBT_DATA_DIR:-$PWD/tmp/dev}" DKBT_PORT="${DKBT_PORT:-5000}" DKBT_BUILD="${DKBT_BUILD:-debug}"
mkdir -p "$DKBT_DATA_DIR/run"
(umask 077; bash config/scripts/make_identity.sh > "$DKBT_DATA_DIR/run/identity")   # the engine reads it once and deletes it
sed -n '/BEGIN CERT/,/END CERT/p' "$DKBT_DATA_DIR/run/identity" > "$DKBT_DATA_DIR/run/certificate"   # what a caller trusts
echo "engine on https://127.0.0.1:$DKBT_PORT (curl --cacert $DKBT_DATA_DIR/run/certificate), data in $DKBT_DATA_DIR, stop with Ctrl+C"
exec "${VENV:-.venv}/bin/python" apps/backend/run_dev.py
