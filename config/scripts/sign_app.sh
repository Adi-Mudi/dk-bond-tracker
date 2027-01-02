#!/usr/bin/env bash
# Stamps the real app on the computer of the Developer. ONLY THE DEVELOPER starts it, in their own terminal: an AI never
# starts it and never sees the password; apksigner asks for it. First the check that this is the tried app, then the stamp.
# The usual way stays the job "sign" on GitHub (.github/workflows/app-release.yml). Decision: docs/adr/0066-the-tried-app.json
# Usage: config/scripts/sign_app.sh IN.apk OUT.apk KEYSTORE ALIAS     Needs the Android build-tools 36.0.0.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
[ $# -eq 4 ] || { echo "usage: sign_app.sh IN.apk OUT.apk KEYSTORE ALIAS"; exit 1; }
if [ ! -t 0 ] || [ ! -t 1 ]; then echo "only the Developer starts this, in a terminal"; exit 1; fi
IN="$1"; OUT="$2"; KS="$3"; ALIAS="$4"
BT="${ANDROID_HOME:-$HOME/android-sdk}/build-tools/36.0.0"; test -x "$BT/apksigner" || { echo "apksigner 36.0.0 not found"; exit 1; }
[ ! -e "$OUT" ] || { echo "$OUT is there already; it is not replaced"; exit 1; }
[ -z "$(git -C "$ROOT" status --porcelain)" ] || { echo "the project folder has changes that are in no commit"; exit 1; }
REAL="$(git -C "$ROOT" rev-parse HEAD)"
# the build writes its commit into the engine inside the app (build_android.sh)
BUILT="$(python3 -I -c '
import io, json, sys, zipfile
engine = zipfile.ZipFile(sys.argv[1]).read("assets/app.zip")
print(json.loads(zipfile.ZipFile(io.BytesIO(engine)).read("build_info.json"))["buildCommit"])' "$IN")"
[ "${#BUILT}" -ge 7 ] && [ "${REAL#"$BUILT"}" != "$REAL" ] || { echo "$IN was built from commit $BUILT, this folder stands at $REAL"; exit 1; }
[ "$("$BT/aapt2" dump packagename "$IN")" = "com.dkbondtracker.app" ] || { echo "$IN is a TEST app; it never gets the app's key"; exit 1; }
python3 -B "$ROOT/config/scripts/check_built_app.py" --lock --as release "$IN"   # exactly the real app, no build for tests with its id
python3 -B "$ROOT/config/scripts/check_same_app.py" "$REAL"
"$BT/apksigner" sign --ks "$KS" --ks-key-alias "$ALIAS" --v1-signing-enabled false --v2-signing-enabled true \
  --v3-signing-enabled true --v4-signing-enabled false --out "$OUT" "$IN"
WANT="$(tr -d ' \n' < "$ROOT/config/settings/security/app-fingerprint.txt")"
GOT="$("$BT/apksigner" verify --print-certs -v "$OUT" | sed -n 's/^Signer #1 certificate SHA-256 digest: //p')"
[ "$GOT" = "$WANT" ] || { rm -f "$OUT"; echo "$OUT: the stamp is not the app's key"; exit 1; }
echo "$OUT: the tried app, stamped with the app's key"
