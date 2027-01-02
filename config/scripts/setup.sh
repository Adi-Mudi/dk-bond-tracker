#!/usr/bin/env bash
# Prepares a computer for work on this project: checks the tools, then installs the exact locked packages.
set -euo pipefail
cd "$(dirname "$0")/../.."
PY="$(cat .python-version)"; FL="$(cat apps/frontend/.flutter-version)"; bad=0
need() { command -v "$1" >/dev/null || { echo "missing: $1 ($2)"; bad=1; }; }
need git "https://git-scm.com"; need uv "https://docs.astral.sh/uv"; need flutter "Flutter $FL, https://docs.flutter.dev/install/archive"; need rsync "from your system's packages"
[ "$bad" = 0 ] || exit 1
flutter --version --machine | grep -q "\"frameworkVersion\": \"$FL\"" || { echo "Flutter must be $FL (apps/frontend/.flutter-version)"; exit 1; }
[ -e .venv ] || uv venv --quiet --python "$PY" .venv
.venv/bin/python -c "import sys; sys.exit('%d.%d' % sys.version_info[:2] != '$PY')" || {
  echo ".venv is not Python $PY. Make a new one with: uv venv --clear --python $PY .venv   then run setup again."; exit 1; }
uv pip sync --quiet --only-binary :all: --require-hashes --python .venv/bin/python apps/backend/requirements-dev.lock
python3 -B config/scripts/issue_number.py setup   # checks before every commit and push; a fixed folder for the whole computer stays
(cd apps/frontend && { flutter pub get --offline --enforce-lockfile || flutter pub get --enforce-lockfile; } >/dev/null)
echo "setup complete. Next: make test, or make run. For an Android build also set ANDROID_HOME and JAVA_HOME (JDK 21)."
