#!/usr/bin/env bash
# Runs app tests as a release runs them: kReleaseMode is true and Dart's asserts are off. `flutter test` can do neither, so a
# fault in the branch of the release (TEST app 5210 asked for the PIN) stays green there. `make coverage-app` and `make test` call it.
# Each file runs twice, with the word that Flutter writes into the real app and into the TEST app (appFlavor): a rule that asks
# for this word instead of the id would open the finished real app and be green in every other test.
# DKBT_RELEASE_RAN names a file that gets one line, test file and app, after each green run: config/scripts/check_ran.py reads it.
# Usage: config/scripts/release_tests.sh test/FILE_test.dart ...     after `flutter pub get`; paths inside apps/frontend
set -euo pipefail
cd "$(dirname "$0")/../../apps/frontend"
[ $# -gt 0 ] || { echo "name the test files"; exit 1; }
FLUTTER="$(dirname "$(dirname "$(readlink -f "$(command -v flutter)")")")"
ENGINE="$FLUTTER/bin/cache/artifacts/engine"; TESTER="$ENGINE/linux-x64"
[ -x "$TESTER/flutter_tester" ] || flutter precache --universal >/dev/null
OUT=build/release-tests; mkdir -p "$OUT"
RAN="${DKBT_RELEASE_RAN:-/dev/null}"; : > "$RAN"   # no line of an older run stays
for file in "$@"; do
  [ -f "$file" ] || { echo "$file is missing"; exit 1; }
  for flavour in real trial; do   # apps/frontend/android/app/build.gradle.kts
  app="$OUT/$(basename "$file" .dart).dill"; rm -f "$app"
  "$FLUTTER/bin/cache/dart-sdk/bin/dartaotruntime" "$TESTER/frontend_server_aot.dart.snapshot" \
    --sdk-root "$ENGINE/common/flutter_patched_sdk/" --target=flutter --no-print-incremental-dependencies \
    -Ddart.vm.profile=false -Ddart.vm.product=true -DDKBT_RELEASE_RUN=true "-DFLUTTER_APP_FLAVOR=$flavour" \
    --packages .dart_tool/package_config.json --output-dill "$app" "$file"
  said="$(FLUTTER_TEST=true timeout -k 5 300 "$TESTER/flutter_tester" --disable-vm-service --disable-dart-asserts --non-interactive \
    --icu-data-file-path="$TESTER/icudtl.dat" --enable-software-rendering --skia-deterministic-rendering --use-test-fonts \
    --disable-asset-fonts --packages=.dart_tool/package_config.json "$app" 2>&1)" || { echo "$said"; echo "$file ($flavour): the run broke off"; exit 1; }
  echo "$said"
  # this program ends with 0 also after a failed test, so its last words count
  grep -qE '\+[1-9][0-9]*: All tests passed!$' <<< "$(tail -1 <<< "$said")" || { echo "$file ($flavour): not green as a release"; exit 1; }
  echo "$file $flavour" >> "$RAN"
  done
done
