#!/usr/bin/env bash
# The update of an installed older app with data, on an emulator (docs/planning/test-plan.json 9.6).
# Usage: config/scripts/update_test.sh <folder with the older source> <apk of the journeys of today> [pack]
#   pack: only the engine of the older app is packed
# The older app is built from its own source, only with the saved website answers of the journeys.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OLDER="$(cd "${1:?usage: update_test.sh <older source> <apk of the journeys>}" && pwd)"
APK="$(realpath "${2:?usage: update_test.sh <older source> <apk of the journeys>}")"
[ "$OLDER" != "$ROOT" ] || { echo "the older source needs a folder of its own"; exit 1; }
if [ "${3:-}" != pack ]; then   # this branch proves the walk: the released 3.5.1 with database version 7 is the older app
  git -C "$OLDER" fetch --quiet --depth 1 origin 94d227ecb073b3d1fd1e73fb1d6b5aca9e757e66
  git -C "$OLDER" checkout --quiet --force FETCH_HEAD
fi
cp "$ROOT/config/scripts/build_android.sh" "$OLDER/config/scripts/build_android.sh"
# an older app that shipped its source is built with its source, so the update goes from source to compiled code
[ -f "$OLDER/config/scripts/compile_engine.py" ] || echo 'print("older app: the source stays")' > "$OLDER/config/scripts/compile_engine.py"
cp "$ROOT/apps/backend/tests/journey_engine.py" "$OLDER/apps/backend/tests/journey_engine.py"
[ -f "$OLDER/apps/backend/tests/web_double.py" ] || echo 'from httpx import ConnectError, MockTransport, Response' > "$OLDER/apps/backend/tests/web_double.py"   # the oldest apps have no door to it
# the engine of the older app is packed the way of today; an app before the one list (packed.py) had these two kinds of files
cp "$ROOT/config/scripts/pack_engine.py" "$OLDER/config/scripts/pack_engine.py"
[ -f "$OLDER/apps/backend/src/shared/packed.py" ] || cat > "$OLDER/apps/backend/src/shared/packed.py" <<'PY'
FILES = ("features/sync/gateways/*/source.json", "shared/http/operations.json")
PY
ENGINE="$OLDER/apps/frontend/build/engine-older"
python3 -B "$OLDER/config/scripts/pack_engine.py" pack "$ENGINE" journeys
[ "${3:-}" != pack ] || exit 0   # tests/integration/test_packed_engine.py looks at this folder
mkdir -p "$OLDER/apps/frontend/integration_test"
# The older app opens its own pages too, with the same 13 bonds, but in the folder of the real app.
sed -e "s/'DKBT_JOURNEYS_FOLDER'/'NO_FOLDER'/" -e '/walk only >/,/< walk only/d' \
  "$ROOT/apps/frontend/integration_test/walk_test.dart" > "$OLDER/apps/frontend/integration_test/journeys_test.dart"
DKBT_BUILD_NAME=3.5.1 DKBT_BUILD_NUMBER=5211 DKBT_JOURNEYS_FOR=phone DKBT_JOURNEYS_PROCESSOR=android-x64 \
  bash "$OLDER/config/scripts/build_android.sh" journeys "$ENGINE"
bash "$ROOT/config/scripts/journeys.sh" "$APK" walk "$OLDER/apps/frontend/build/app/outputs/flutter-apk/app-debug.apk"
