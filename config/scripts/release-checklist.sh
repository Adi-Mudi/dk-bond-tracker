#!/bin/sh
set -u

VER="${1:-}"
[ -n "$VER" ] || { echo "usage: sh config/scripts/release-checklist.sh X.Y.Z"; exit 2; }
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT" || exit 2
FAILS=0

fail() {
  echo "release-checklist: FAIL $1"
  FAILS=$((FAILS + 1))
}

GRADLE="legacy/android/app/build.gradle"

VN="$(sed -n 's/^[[:space:]]*versionName[[:space:]]*"\([^"]*\)".*/\1/p' "$GRADLE" | head -n 1)"
VC="$(sed -n 's/^[[:space:]]*versionCode[[:space:]]*\([0-9][0-9]*\).*/\1/p' "$GRADLE" | head -n 1)"

if [ "$VN" = "$VER" ] && [ -n "$VC" ]; then
  :
else
  fail "version: legacy/android/app/build.gradle versionName is '${VN:-missing}' (expected $VER) and versionCode is '${VC:-missing}'"
fi

grep -q "^version = \"$VER\"" apps/backend/pyproject.toml || fail "version: apps/backend/pyproject.toml version is not $VER"
grep -q "APP_VERSION = \"$VER\"" legacy/src/version.py || fail "version: legacy/src/version.py APP_VERSION is not $VER"
grep -q "$VER" legacy/android/README.md || fail "version: legacy/android/README.md does not contain $VER"

TPL="docs/release_note_template.json"
if [ ! -f "$TPL" ]; then
  fail "release-note template: $TPL is missing"
elif ! python3 -c "import json,sys; d=json.load(open('$TPL')); ids=[s.get('id') for s in d.get('sections',[])]; sys.exit(0 if 'signing_model' in ids and 'migration_flow' in ids else 1)" 2>/dev/null; then
  fail "release-note template: $TPL does not parse as JSON or lacks signing_model/migration_flow sections"
fi

if git ls-files legacy/android | grep -E '\.jks$|\.keystore$|keystore\.properties$' >/dev/null; then
  fail "signing material: tracked *.jks, *.keystore or keystore.properties under legacy/android/"
fi

WF=".github/workflows/android-release.yml"
if [ ! -f "$WF" ]; then
  fail "release workflow: $WF is missing"
elif ! grep -q "'v\*'" "$WF" || grep -q "branches:" "$WF"; then
  fail "release workflow: $WF does not trigger only on v* tags"
fi

if grep -qiE "(may|might|could|can) (lose|wipe)|data (may be|will be|is) (lost|wiped)|expect(ed)? (data )?loss|routine data loss|lose your data" "$TPL" legacy/android/SIGNING.md 2>/dev/null; then
  fail "data-loss wording: $TPL or legacy/android/SIGNING.md normalises update data loss"
fi


# contract checks (AGY F-CHK-10): spec validity + breaking-change diff; the tool comes from the lock file of config/settings/api-tools
if [ -f contracts/openapi.yaml ]; then
  if command -v npm >/dev/null 2>&1; then
    npm_config_ignore_scripts=true npm ci --prefix config/settings/api-tools --no-audit --no-fund --silent
    config/settings/api-tools/node_modules/.bin/spectral lint contracts/openapi.yaml --ruleset contracts/.spectral.yaml >/dev/null 2>&1 || fail "contract: spectral lint failed on contracts/openapi.yaml"
  fi
  if command -v oasdiff >/dev/null 2>&1; then
    PREV_SPEC="$(mktemp)"
    if git show "$(git describe --tags --abbrev=0 2>/dev/null || echo HEAD~1):contracts/openapi.yaml" >"$PREV_SPEC" 2>/dev/null; then
      oasdiff breaking "$PREV_SPEC" contracts/openapi.yaml >/dev/null 2>&1 || fail "contract: oasdiff reports breaking changes vs last release (MAJOR bump + 12-month deprecation window required)"
    else
      echo "release-checklist: no previous release spec found — first-release baseline (oasdiff diff skipped)"
    fi
    rm -f "$PREV_SPEC"
  fi
  python3 -c "import yaml,sys; yaml.safe_load(open('contracts/openapi.yaml'))" || fail "contract: openapi.yaml does not parse"
else
  fail "contract: contracts/openapi.yaml missing"
fi

if [ "$FAILS" -eq 0 ]; then
  echo "release-checklist: ALL GREEN ($VER)"
  exit 0
fi
exit 1
