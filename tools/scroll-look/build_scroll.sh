#!/usr/bin/env bash
# build_scroll.sh <old|new> <output folder>: one finished measuring app from a clean checkout, <output folder>/scroll-<old|new>.apk
# build_scroll.sh check <apk>: only the checks of a finished file
# It needs what config/scripts/build_android.sh needs (JAVA_HOME = JDK 21, the pinned Flutter, ANDROID_HOME). Nothing is
# signed with a key of ours: Gradle takes the throwaway debug key of this computer, the Developer signs on their own one.
# One file without --split-per-abi, so the number in the file is the number on the phone: 5210.
# It holds both processors: a release for arm64 alone is refused, because the lock list (gradle.lockfile) names both.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
ID=com.dkbondtracker.app.test NUMBER=5210
stop() { echo "STOP: $*" >&2; exit 1; }
inside() { unzip -p "$APK" "$1" 2>/dev/null; }
has() { grep -qa -- "$1" "$PARTS/libapp.so"; }

check() {   # check <apk>: red when the id, the number, the mode or the folder is wrong
  APK="$1"; local tool said bad=0
  [ -s "$APK" ] || stop "$APK is missing"
  tool="${AAPT2:-$(find "${ANDROID_HOME:-${ANDROID_SDK_ROOT:-/none}}/build-tools" -name aapt2 2>/dev/null | sort -V | tail -1)}"
  [ -x "$tool" ] || stop "aapt2 is missing: set ANDROID_HOME, without it nothing is proved"
  PARTS="$(mktemp -d)"; trap 'rm -rf "$PARTS"' EXIT
  said="$("$tool" dump badging "$APK")" || stop "aapt2 cannot read $APK"
  wrong() { echo "WRONG: $*" >&2; bad=1; }
  grep -q "^package: name='$ID' " <<< "$said" || wrong "the id is not $ID: $(head -1 <<< "$said")"
  grep -q "^package: .* versionCode='$NUMBER' " <<< "$said" || wrong "the number is not $NUMBER: $(head -1 <<< "$said")"
  if grep -q '^application-debuggable' <<< "$said"; then wrong "it is a debug file"; fi
  # only where our Dart code lies: the Python part always brings a third folder, armeabi-v7a
  [ "$(unzip -Z1 "$APK" | sed -n 's#^lib/\([^/]*\)/libapp[.]so$#\1#p' | sort -u | xargs)" = "arm64-v8a x86_64" ] || wrong "it is not for the two processors arm64-v8a and x86_64"
  inside lib/arm64-v8a/libapp.so > "$PARTS/libapp.so" || true
  if [ ! -s "$PARTS/libapp.so" ]; then wrong "there is no compiled Dart code: no release"
  else
    # The compiler keeps only the words that can still be said: in a release nobody can say "NOT release", and without the
    # folder "journeys" everything behind the first line of main is gone, also the folder "start-times".
    if has "NOT release"; then wrong "it is no release build"; fi
    has "files/start-times" || wrong "it has no data folder of its own (DKBT_JOURNEYS_FOLDER is not journeys) or is another test"
    has "scrolling with " || wrong "the test that scrolls is not inside"
  fi
  [ "$bad" = 0 ] || stop "do not use $APK"
  echo "good: $ID, number $NUMBER, release, arm64 and x86_64, own folder"
}

case "${1:-}" in
  check) check "$(realpath "${2:?usage: build_scroll.sh check <apk>}")"; exit 0 ;;
  old) COMMIT=20370c36769144b1384796ff436fbf1d70c57214 ;;
  new) COMMIT=a2c143a1d76c5b76d9803c5ec77fd07fc8e587c3 ;;   # fixed: only code that the phone knows is compared
  *) stop "usage: build_scroll.sh <old|new> <output folder>" ;;
esac
mkdir -p "${2:?usage: build_scroll.sh <old|new> <output folder>}"; OUT="$(cd "$2" && pwd)"; WORK="$OUT/checkout-$1"
[ ! -e "$WORK" ] && [ ! -e "$OUT/scroll-$1.apk" ] || stop "$WORK or the finished file is there already: give a new folder"
git -C "$ROOT" cat-file -e "$COMMIT^{commit}" 2>/dev/null || git -C "$ROOT" fetch -q origin "$COMMIT"
git clone -q --no-checkout "$ROOT" "$WORK"
git -C "$WORK" cat-file -e "$COMMIT^{commit}" 2>/dev/null || git -C "$WORK" fetch -q "$ROOT" "$COMMIT"
git -C "$WORK" checkout -q --detach "$COMMIT"
[ "$(git -C "$WORK" rev-parse HEAD)" = "$COMMIT" ] || stop "this is not $COMMIT"
python3 -B "$HERE/prepare_scroll.py" "$WORK"
unset DKBT_BUILD_NAME DKBT_BUILD_NUMBER   # the number stands in the pubspec.yaml of this checkout
DKBT_JOURNEYS_FOR=speed DKBT_SPEED_BUILD=release DKBT_JOURNEYS_PROCESSOR=android-arm64,android-x64 bash "$WORK/config/scripts/build_android.sh" journeys
cp "$WORK/apps/frontend/build/app/outputs/flutter-apk/app-release.apk" "$OUT/building.apk"
(check "$OUT/building.apk")
mv "$OUT/building.apk" "$OUT/scroll-$1.apk"
(cd "$OUT" && sha256sum "scroll-$1.apk" | tee "scroll-$1.apk.sha256")
echo "finished: $OUT/scroll-$1.apk from $COMMIT"
