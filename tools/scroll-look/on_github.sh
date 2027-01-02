#!/usr/bin/env bash
# on_github.sh <folder to keep>: the whole way on a runner of GitHub with a running emulator (DKBT_DEVICE): the invented bonds, the
# three files, the proof. Kept are the files, their sums and the log; nothing of it is a release and nothing is signed by us.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"; KEEP="${1:?usage: on_github.sh <folder to keep>}"
WORK="${RUNNER_TEMP:?only on a runner of GitHub}/measure"; mkdir -p "$WORK" "$KEEP"; KEEP="$(cd "$KEEP" && pwd)"
PYTHON="$(find "${RUNNER_TOOL_CACHE:?}/Python" -path "*/$(cut -d. -f1,2 "$ROOT/.python-version")*/x64/bin/python3" | sort -V | tail -1)"
"${PYTHON:?the Python of the engine is not on this runner}" -m venv "$WORK/venv"
seen() { local code=$?; [ "$code" = 0 ] || { timeout 60 adb -s "${DKBT_DEVICE:-}" logcat -d > "$KEEP/phone.log"; timeout 60 adb -s "${DKBT_DEVICE:-}" exec-out screencap -p > "$KEEP/phone.png"; } || true; exit "$code"; }
trap seen EXIT   # after a fault: what the phone wrote and showed at that moment
"$WORK/venv/bin/pip" install --quiet --only-binary=:all: --require-hashes -r "$ROOT/apps/backend/requirements-dev.lock"
{
  "$WORK/venv/bin/python" -B "$HERE/invented_bonds.py" "$WORK/bonds"
  bash "$HERE/build_scroll.sh" "$WORK/files"
  cp "$WORK/files/"{A,B,reader}.apk "$WORK/files/"{files,content}.sum "$WORK/bonds/"bonds-{12,100}.db "$KEEP"
  echo "=== the proof, $(date +%T)"
  bash "$HERE/prove_untouched.sh" "$WORK/files" "$WORK/bonds"
} 2>&1 | tee "$KEEP/measure.log"
