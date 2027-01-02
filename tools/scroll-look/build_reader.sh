#!/usr/bin/env bash
# build_reader.sh <folder with Gradle's debug.keystore> <checkout of our base> <new file>: the reader file, without Gradle. Android
# installs it over A and B only when it carries their signature, so it gets the same throwaway key; no other place is looked at.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; KEY="${1:?folder of the key}/debug.keystore"; SDKS="${2:?checkout}/apps/frontend/android/gradle/libs.versions.toml"; NEW="${3:?new file}"
[ -s "$KEY" ] || { echo "STOP: Gradle left no debug key in $1" >&2; exit 1; }
TOOLS="$(find "${ANDROID_HOME:?}/build-tools" -mindepth 1 -maxdepth 1 | sort -V | tail -1)"
sdk() { sed -n "s/^$1 *= *\"\([0-9]*\)\".*/\1/p" "$SDKS"; }
"$TOOLS/aapt2" link -I "$ANDROID_HOME/platforms/android-$(sdk compileSdk)/android.jar" --manifest "$HERE/reader-manifest.xml" \
  --min-sdk-version "$(sdk minSdk)" --target-sdk-version "$(sdk targetSdk)" --version-code 5212 --version-name "$(git -C "$HERE" rev-parse HEAD)" -o "$NEW"
"$TOOLS/apksigner" sign --ks "$KEY" --ks-key-alias androiddebugkey --ks-pass pass:android "$NEW"
rm -f "$NEW.idsig"
