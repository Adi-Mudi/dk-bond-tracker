#!/usr/bin/env bash
# Security checks, the same here and on GitHub: known weak or harmful packages, forgotten keys, safe workflow files.
# Usage: config/scripts/security.sh [packages|secrets|workflows ...]   no word: all three. A tool that cannot run is a failure.
#        config/scripts/security.sh makers             the program that writes the parts list is signed by its makers
#        config/scripts/security.sh links              no link in our documents leads to nothing (inside the project)
#        config/scripts/security.sh outside            the same for addresses of other websites (only the daily job)
#        config/scripts/security.sh staged             keys in the changes ready for a commit (the pre-commit hook)
#        config/scripts/security.sh apk APP.apk ...    keys, size, permissions and debug symbols of built app files (the release, before publishing)
#        config/scripts/security.sh sbom PARTS.cdx.json  known weaknesses in the parts list of a released app
set -euo pipefail
cd "$(dirname "$0")/../.."
BIN="${DKBT_TOOLS:-$HOME/.cache/dkbt-tools}"; mkdir -p "$BIN"
RUN="$(mktemp -d "$BIN/run.XXXX")"; trap 'rm -rf "$RUN"' EXIT

# fetch NAME FILE URL SHA256: downloads one pinned tool once; the checksum is looked at before every run
# login: the proof of the makers is read with a login of GitHub. There it must be: a check that cannot run is red.
login() {   # WHAT
  if [ -n "${GH_TOKEN:-}" ] || gh auth token >/dev/null 2>&1; then return 0; fi
  [ -z "${GITHUB_ACTIONS:-}" ] || { echo "$1: this step has no GH_TOKEN, so nobody looked who made the file"; exit 1; }
  echo "$1: no login of GitHub on this computer, who made the file is looked at only there"; return 1
}
# signed REPO: the file just loaded was made by the makers of this GitHub project
signed() {
  login "$1" || return 0
  gh attestation verify "$FILE" --repo "$1" >/dev/null || { echo "$1: the file is not signed by its makers"; exit 1; }
}
proven() {   # REPO FILE-OF-THE-RELEASE: like signed, for a maker who puts the proof (SLSA) beside the files of the release
  login "$1" || return 0
  curl -fsSL --retry 3 --max-time 120 -o "$RUN/proof.jsonl" "https://github.com/$1/releases/download/$2"
  gh attestation verify "$FILE" --repo "$1" --bundle "$RUN/proof.jsonl" --predicate-type https://slsa.dev/provenance/v0.2 \
    --signer-repo slsa-framework/slsa-github-generator >/dev/null || { echo "$1: the file is not made by its makers"; exit 1; }
}
fetch() {
  local dir="$BIN/$1-${4:0:12}"
  if ! echo "$4  $dir/$2" | sha256sum --quiet -c - >/dev/null 2>&1; then
    mkdir -p "$dir"; curl -fsSL --retry 3 --max-time 120 -o "$dir/$2" "$3"
    echo "$4  $dir/$2" | sha256sum --quiet -c - || { echo "$1: not the recorded file, not used"; exit 1; }
  fi
  FILE="$dir/$2"
  local run; run="$(mktemp -d "$RUN/$1.XXXX")"   # unpacked fresh from the checked file for each run, also when two runs meet
  case "$2" in *.tar.gz) tar -xzf "$dir/$2" -C "$run";; *) install -m 755 "$dir/$2" "$run/$1";; esac
  TOOL="$(find "$run" -type f -name "$1" | head -1)"; [ -n "$TOOL" ] || { echo "$1: program not found"; exit 1; }
}

packages() {   # OSV data: known weaknesses and the list of harmful packages (MAL-); the lock files name every package, nothing is looked up
  fetch osv-scanner osv-scanner_linux_amd64 https://github.com/google/osv-scanner/releases/download/v2.7.0/osv-scanner_linux_amd64 \
    160c6253e2922e9e0a6a9771c5c4c40a4b3c6090b34a3cdd5e80c96cc2e4218b
  proven google/osv-scanner v2.7.0/multiple.intoto.jsonl
  local lists=() f allowed
  for f in apps/backend/requirements*.lock; do lists+=(-L "requirements.txt:$f"); done
  "$TOOL" scan source --no-resolve -L apps/frontend/pubspec.lock   # its licences: config/scripts/check_licences.py
  allowed="$(python3 -c 'import json; print(",".join(x for x in json.load(open("docs/stack/licences.json"))["allowed_in_the_app"] if " " not in x))')"
  "$TOOL" scan source --no-resolve --config config/settings/security/osv-scanner.toml --licenses="$allowed" "${lists[@]}" \
    -L gradle.lockfile:apps/frontend/android/app/gradle.lockfile
  "$TOOL" scan source --no-resolve -L config/settings/api-tools/package-lock.json   # the two npm tools and all they bring
}

makers() {   # syft writes the parts list of each release: the checksum in app-release.yml stands in the list that its makers signed
  local version sum
  fetch cosign cosign-linux-amd64 https://github.com/sigstore/cosign/releases/download/v3.1.7/cosign-linux-amd64 \
    51c91de4d1a42872db0067b48518175e8cb08f6c1d53c21bdc8cb1c552f53afe
  version="$(sed -nE 's|.*/syft_([0-9.]+)_linux_amd64.tar.gz$|\1|p' .github/workflows/app-release.yml)"
  sum="$(sed -nE 's|.*SYFT_SHA256: ([0-9a-f]{64})$|\1|p' .github/workflows/app-release.yml)"
  local list="syft_${version}_checksums.txt" file
  for file in "$list" "$list.sigstore.json"; do
    curl -fsSL --retry 3 --max-time 120 -o "$RUN/$file" "https://github.com/anchore/syft/releases/download/v$version/$file"
  done
  "$TOOL" verify-blob "$RUN/$list" --bundle "$RUN/$list.sigstore.json" \
    --certificate-identity-regexp '^https://github\.com/anchore/syft/\.github/workflows/release\.yaml@refs/' \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com
  grep -qx "$sum  syft_${version}_linux_amd64.tar.gz" "$RUN/$list" || { echo "syft: its makers signed another file than ours"; exit 1; }
}

gitleaks() {
  fetch gitleaks gitleaks_8.30.1_linux_x64.tar.gz https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz \
    551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
}

secrets() {   # every commit that leads to this one
  gitleaks
  "$TOOL" git --redact --no-banner --verbose --log-opts=HEAD --gitleaks-ignore-path config/settings/security/gitleaks-ignore.txt .
}

staged() {   # the changes ready for a commit
  gitleaks
  "$TOOL" git --staged --redact --no-banner --verbose --gitleaks-ignore-path config/settings/security/gitleaks-ignore.txt .
}

apk() {   # every file inside each app, unpacked
  local f dir found z b
  gitleaks
  python3 -B config/scripts/check_built_app.py "$@"   # size, permissions, parts and debug symbols
  for f in "$@"; do
    dir="$(mktemp -d "$RUN/apk.XXXX")"; unzip -q "$f" -d "$dir"
    for _ in 1 2 3 4 5 6; do   # the sixth pass only proves nothing is left   # packed files inside packed files, up to 5 levels: each is unpacked in place of itself
      found=0
      while IFS= read -r -d '' z; do   # unpacked, or, if it cannot be, kept under another name and scanned as it is
        if unzip -q -o "$z" -d "$z.d" 2>/dev/null; then rm -f "$z"; else mv "$z" "${z%.*}_${z##*.}.raw"; fi; found=1
      done \
        < <(find "$dir" -type f \( -name '*.zip' -o -name '*.jar' -o -name '*.aar' -o -name '*.whl' \) -print0)
      [ "$found" = 1 ] || break
    done
    [ "$found" = 0 ] || { echo "$f: packed more than 5 levels deep, not checked"; exit 1; }
    while IFS= read -r -d '' b; do strings -n 8 "$b" > "$b.txt"; done < <(find "$dir" \( -name '*.so' -o -name '*.dex' -o -name '*.raw' \) -print0)   # readable text of programs
    "$TOOL" dir --config config/settings/security/gitleaks-apk.toml --redact --no-banner --verbose "$dir" || { echo "$f: a key-like text is inside the app"; exit 1; }
    echo "$f: no key inside"
  done
}

sbom() {   # the parts list of a released app against today's weaknesses
  fetch osv-scanner osv-scanner_linux_amd64 https://github.com/google/osv-scanner/releases/download/v2.7.0/osv-scanner_linux_amd64 \
    160c6253e2922e9e0a6a9771c5c4c40a4b3c6090b34a3cdd5e80c96cc2e4218b
  proven google/osv-scanner v2.7.0/multiple.intoto.jsonl
  local f
  for f in "$@"; do "$TOOL" scan source --no-resolve --config config/settings/security/osv-scanner.toml -L "$f"; done
}

workflows() {
  local shell
  fetch shellcheck shellcheck-v0.11.0.linux.x86_64.tar.gz https://github.com/koalaman/shellcheck/releases/download/v0.11.0/shellcheck-v0.11.0.linux.x86_64.tar.gz \
    b7af85e41cc99489dcc21d66c6d5f3685138f06d34651e6d34b42ec6d54fe6f6
  shell="$TOOL"   # named here, so this computer and GitHub use the same one
  fetch actionlint actionlint_1.7.12_linux_amd64.tar.gz https://github.com/rhysd/actionlint/releases/download/v1.7.12/actionlint_1.7.12_linux_amd64.tar.gz \
    8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8
  signed rhysd/actionlint
  "$TOOL" -shellcheck "$shell"
  "$shell" config/scripts/*.sh tools/git-hooks/*   # our own scripts too
  fetch zizmor zizmor-x86_64-unknown-linux-gnu.tar.gz https://github.com/zizmorcore/zizmor/releases/download/v1.33.1/zizmor-x86_64-unknown-linux-gnu.tar.gz \
    3e6a301c7a820a2501915f5a9de8c0486da82bdec7965f068477538a98743d43
  signed zizmorcore/zizmor
  if [ -n "${GH_TOKEN:-}" ]; then   # with a login it also asks GitHub whether a pinned commit is real and has known weaknesses
    "$TOOL" .github
  else
    echo "zizmor: no GH_TOKEN, so the checks that ask GitHub are left out here; GitHub always runs them"
    "$TOOL" --offline .github
  fi
}

lychee() {   # reads links; it changes nothing and is never in the app
  fetch lychee lychee-x86_64-unknown-linux-gnu.tar.gz https://github.com/lycheeverse/lychee/releases/download/lychee-v0.24.2/lychee-x86_64-unknown-linux-gnu.tar.gz \
    1f4e0ef7f6554a6ed33dd7ac144fb2e1bbed98598e7af973042fc5cd43951c9a
}
links() {
  lychee; local dir; dir="$(dirname "$TOOL")"
  PATH="$dir:$PATH" python3 -B tools/records/check_documents.py links
  [ -z "${TEST_LINKS:-}" ] || PATH="$dir:$PATH" python3 -B -m pytest -q -p no:cacheprovider tests/integration/test_documents.py -k link   # GitHub: the check finds planted mistakes
}
outside() { lychee; PATH="$(dirname "$TOOL"):$PATH" python3 -B tools/records/check_documents.py outside; }

[ $# -gt 0 ] || set -- packages secrets workflows
case "$1" in
  apk|sbom) part="$1"; shift; [ $# -gt 0 ] || { echo "$part: name the files"; exit 1; }; echo "== $part"; "$part" "$@";;
  *) for part in "$@"; do
       case "$part" in packages|secrets|workflows|makers|links|outside|staged) echo "== $part"; "$part";; *) echo "unknown part: $part"; exit 1;; esac
     done;;
esac
echo "security: no problem found"
