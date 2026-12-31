#!/usr/bin/env bash
# Checks app files before they are published or installed: made by our release workflow on GitHub (proof of origin)
# and stamped only with the app's key (fingerprint in config/settings/security/app-fingerprint.txt, not a secret),
# from what the Developer tried as TEST app (check_same_app.py; the proof of origin names the commit).
# Usage: config/scripts/verify_release.sh APP.apk [APP.apk ...]   Needs gh (logged in) and the Android build-tools 36.0.0.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
REPO="Adi-Mudi/dk-bond-tracker"; WORKFLOW="$REPO/.github/workflows/app-release.yml"
WANT="$(tr -d ' \n' < "$ROOT/config/settings/security/app-fingerprint.txt")"
BT="${ANDROID_HOME:-$HOME/android-sdk}/build-tools/36.0.0"; test -x "$BT/apksigner" || { echo "apksigner 36.0.0 not found"; exit 1; }
[ $# -gt 0 ] || { echo "usage: verify_release.sh APP.apk ..."; exit 1; }
for apk in "$@"; do
  commit="$(gh attestation verify "$apk" --repo "$REPO" --signer-workflow "$WORKFLOW" --format json \
    --jq '[.[].verificationResult.signature.certificate.sourceRepositoryDigest] | unique | join(" ")')" \
    || { echo "$apk: no valid proof that our release workflow made it"; exit 1; }
  info="$("$BT/apksigner" verify --print-certs -v "$apk" 2>/dev/null)" || { echo "$apk: the stamp is broken"; exit 1; }
  grep -q '^Number of signers: 1$' <<< "$info" || { echo "$apk: not exactly one stamp"; exit 1; }
  [ "$(sed -n 's/^Signer #1 certificate SHA-256 digest: //p' <<< "$info")" = "$WANT" ] || { echo "$apk: not stamped with the app's key"; exit 1; }
  [[ "$commit" =~ ^[0-9a-f]{40}$ ]] || { echo "$apk: its proof names no single commit"; exit 1; }
  python3 -B "$ROOT/config/scripts/check_same_app.py" --github "$commit" || { echo "$apk: not the app that the Developer tried"; exit 1; }
  echo "$apk: made by $WORKFLOW, stamped with the app's key"
done
