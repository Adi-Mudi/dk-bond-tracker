#!/usr/bin/env bash
# Checks the folder plan on the files that belong to the repository, not on local files such as .venv or build outputs.
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p tmp; COPY="$(mktemp -d -p "$PWD/tmp")"; trap 'rm -rf "$COPY"' EXIT
git ls-files -z -co --exclude-standard | while IFS= read -r -d '' f; do if [ -e "$f" ]; then printf '%s\0' "$f"; fi; done | tar --null -T - -cf - | tar -x -C "$COPY"
git -C "$COPY" init -q; git -C "$COPY" -c core.safecrlf=false add -Af
python3 -B tools/structure/check_structure.py --root "$COPY" --stages overview,requirements,design,implementation --exclude legacy
