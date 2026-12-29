#!/usr/bin/env bash
# The update of an installed older app with data, on an emulator (docs/planning/test-plan.md 9.6).
# Usage: config/scripts/update_test.sh <folder with the older source> <apk of the journeys of today>
# The older app is built from its own source, only with the saved website answers of the journeys.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OLDER="$(cd "${1:?usage: update_test.sh <older source> <apk of the journeys>}" && pwd)"
APK="$(realpath "${2:?usage: update_test.sh <older source> <apk of the journeys>}")"
[ "$OLDER" != "$ROOT" ] || { echo "the older source needs a folder of its own"; exit 1; }
cp "$ROOT/config/scripts/build_android.sh" "$OLDER/config/scripts/build_android.sh"
cp "$ROOT/apps/backend/tests/journey_engine.py" "$OLDER/apps/backend/tests/journey_engine.py"
mkdir -p "$OLDER/apps/frontend/integration_test"
printf "import 'package:app/main.dart' as app;\n\nvoid main() => app.main();\n" > "$OLDER/apps/frontend/integration_test/journeys_test.dart"
DKBT_JOURNEYS_FOR=phone DKBT_JOURNEYS_PROCESSOR=android-x64 bash "$OLDER/config/scripts/build_android.sh" journeys
bash "$ROOT/config/scripts/journeys.sh" "$APK" older "$OLDER/apps/frontend/build/app/outputs/flutter-apk/app-debug.apk"
