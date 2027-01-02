#!/usr/bin/env bash
# The update of an installed older app with data, on an emulator (docs/planning/test-plan.json 9.6).
# Usage: config/scripts/update_test.sh <folder with the older source> <apk of the journeys of today> [pack]
#   pack: only the engine of the older app is packed
# The older app is built from its own source, only with the saved website answers of the journeys.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OLDER="$(cd "${1:?usage: update_test.sh <older source> <apk of the journeys>}" && pwd)"
APK="$(realpath "${2:?usage: update_test.sh <older source> <apk of the journeys>}")"
trap '[ "${3:-}" = pack ] || rm -f "$(dirname "$APK")/real-id.apk"' EXIT   # the app with the real id never stays, also after a failure
[ "$OLDER" != "$ROOT" ] || { echo "the older source needs a folder of its own"; exit 1; }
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
# The app takes the key of its engine and deletes the file; here it is handed on, so that the bonds can be saved.
cat > "$OLDER/apps/frontend/integration_test/journeys_test.dart" <<'DART'
import 'dart:io';

import 'package:app/core/network/engine.dart';
import 'package:flutter/widgets.dart';
import 'package:path_provider/path_provider.dart';
import 'package:serious_python/serious_python.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const SizedBox.expand());
  final data = await getApplicationSupportDirectory();
  final engine = Engine(
    dataDir: data,
    limit: const Duration(seconds: 90),
    run: (environment) async {
      final problem = await SeriousPython.run(environmentVariables: environment);
      if (problem != null) throw StateError(problem);
    },
  );
  await engine.start(release: false);
  File('${data.path}/journey-nonce').writeAsStringSync(engine.nonce);
}
DART
DKBT_JOURNEYS_FOR=phone DKBT_JOURNEYS_PROCESSOR=android-x64 bash "$OLDER/config/scripts/build_android.sh" journeys "$ENGINE"
bash "$ROOT/config/scripts/journeys.sh" "$APK" older "$OLDER/apps/frontend/build/app/outputs/flutter-apk/app-debug.apk"
