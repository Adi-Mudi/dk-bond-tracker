#!/usr/bin/env bash
# build_scroll.sh <new folder>: the measuring files A.apk, B.apk and reader.apk from one clean checkout of our base, and control.apk
# for the proof only. Made for the GitHub runner: it needs what config/scripts/build_android.sh needs (JAVA_HOME = JDK 21, the
# pinned Flutter, ANDROID_HOME). Nothing is signed with a key of ours: Gradle makes a debug key in a folder that is gone with the
# end of this script, and the Developer signs on their own computer. One file for both processors, without --split-per-abi, so the number stays 5212.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
stop() { echo "STOP: $*" >&2; exit 1; }
check() { python3 -B "$HERE/check_file.py" "$@"; }
refused() { if check "$1" "$2"; then stop "$2 passes as $1: the check sees nothing"; fi; }
mkdir -p "${1:?usage: build_scroll.sh <new folder>}"; OUT="$(cd "$1" && pwd)"; WORK="$OUT/checkout"
[ ! -e "$WORK" ] || stop "$WORK is there already: give a new folder"
BASE="$(python3 -B "$HERE/prepare_scroll.py" base)"
git init -q "$WORK"; git -C "$WORK" fetch -q --depth 1 "$(git -C "$ROOT" remote get-url origin)" "$BASE"; git -C "$WORK" checkout -q --detach "$BASE"
[ "$(git -C "$WORK" rev-parse HEAD)" = "$BASE" ] || stop "this is not $BASE"

KEY="$OUT/key"; mkdir "$KEY"; trap 'rm -rf "${KEY:?}"' EXIT
export ANDROID_USER_HOME="$KEY"   # Gradle leaves its debug key here; A, B and the reader need the same one

unset DKBT_BUILD_NAME DKBT_BUILD_NUMBER SOURCE_DATE_EPOCH   # the number stands in the pubspec.yaml of this checkout
for kind in A control B; do   # one checkout, so that A and B differ only in what the patch takes back
  echo "=== build $kind, $(date +%T)"; df -h "$OUT" | tail -1
  git -C "$WORK" restore .
  python3 -B "$HERE/prepare_scroll.py" "$WORK" "$kind"
  DKBT_JOURNEYS_FOR=speed DKBT_SPEED_BUILD=release DKBT_JOURNEYS_PROCESSOR=android-arm64,android-x64 bash "$WORK/config/scripts/build_android.sh" journeys
  mv "$WORK/apps/frontend/build/app/outputs/flutter-apk/app-release.apk" "$OUT/$kind.apk"
done
(cd "$WORK/apps/frontend/android" && ./gradlew --stop >/dev/null 2>&1) || true

echo "=== build reader, $(date +%T)"
TOOLS="$(find "$ANDROID_HOME/build-tools" -mindepth 1 -maxdepth 1 | sort -V | tail -1)"
sdk() { sed -n "s/^$1 *= *\"\([0-9]*\)\".*/\1/p" "$WORK/apps/frontend/android/gradle/libs.versions.toml"; }
[ -s "$KEY/debug.keystore" ] || stop "Gradle left no debug key in its folder"
"$TOOLS/aapt2" link -I "$ANDROID_HOME/platforms/android-$(sdk compileSdk)/android.jar" --manifest "$HERE/reader-manifest.xml" \
  --min-sdk-version "$(sdk minSdk)" --target-sdk-version "$(sdk targetSdk)" --version-code 5212 --version-name "$(git -C "$ROOT" rev-parse HEAD)" -o "$OUT/reader.apk"
"$TOOLS/apksigner" sign --ks "$KEY/debug.keystore" --ks-key-alias androiddebugkey --ks-pass pass:android "$OUT/reader.apk"
rm -f "$OUT/reader.apk.idsig"

echo "=== the checks, each red once with a real file"
for one in A B reader; do python3 -B "$HERE/check_file.py" "$one" "$OUT/$one.apk" | grep -q "built by $(git -C "$ROOT" rev-parse HEAD)" || stop "$one.apk does not name its commit"; done
check A "$OUT/A.apk"; check B "$OUT/B.apk"; check reader "$OUT/reader.apk"
refused A "$OUT/B.apk"; refused B "$OUT/A.apk"; refused A "$OUT/control.apk"; refused A "$OUT/reader.apk"; refused reader "$OUT/A.apk"
# the sum of a file changes with its signature, the sum of its content does not
(cd "$OUT" && sha256sum A.apk B.apk reader.apk | tee files.sum && python3 -B "$HERE/content_sum.py" A.apk B.apk reader.apk | tee content.sum)

echo "=== signed anew with another key, as the Developer does it: id, number, commit and content stay"
mkdir "$OUT/anew"; "$JAVA_HOME/bin/keytool" -genkeypair -keystore "$OUT/anew/other.keystore" -storepass android -keypass android -alias other -dname CN=other -keyalg RSA -validity 2 2>/dev/null
for one in A B reader; do
  "$TOOLS/apksigner" sign --ks "$OUT/anew/other.keystore" --ks-key-alias other --ks-pass pass:android \
    --v1-signing-enabled false --v2-signing-enabled true --v3-signing-enabled false --v4-signing-enabled false --out "$OUT/anew/$one.apk" "$OUT/$one.apk"
  check "$one" "$OUT/anew/$one.apk"
  if cmp -s "$OUT/$one.apk" "$OUT/anew/$one.apk"; then stop "$one.apk was not signed anew"; fi
done
(cd "$OUT/anew" && python3 -B "$HERE/content_sum.py" A.apk B.apk reader.apk) | diff - "$OUT/content.sum" || stop "a new signature changed the content"
rm -f "$OUT/anew/"*
echo "a new signature changes nothing inside"
