#!/usr/bin/env bash
# Checks the folder plan on the files that belong to the repository, not on local files such as .venv or build outputs.
set -euo pipefail
cd "$(dirname "$0")/../.."
# Git does not know empty folders, and the folder plan allows none (DOC.14). Ignored folders and legacy/ are left out.
EMPTY="$(find . \( -name .git -o -path ./legacy -o -path ./tmp -o -name .venv -o -name node_modules -o -name build -o -name .dart_tool \) -prune -o -type d -empty -printf '%P/\n' | while IFS= read -r d; do git check-ignore -q "$d" || echo "  $d"; done)"
if [ -n "$EMPTY" ]; then printf 'empty folders:\n%s\n' "$EMPTY"; exit 1; fi
# A folder that holds only ignored files is on no list and in no commit: it is a mistake. Folders ignored as a whole are left out.
ONLY="$(git ls-files -oi --exclude-standard --directory | { grep -vE '^(legacy|tmp)/' || true; } | sed -n 's#/[^/]*$##p; s#/$##p' | { grep -v '/src/main/java' || true; } | sort -u | while IFS= read -r d; do   # Flutter writes that one itself
  git check-ignore -q "$d" || git check-ignore -q "$d/" || [ -n "$(git ls-files -co --exclude-standard "$d" | head -1)" ] || echo "  $d/"; done)"
if [ -n "$ONLY" ]; then printf 'folders with only ignored files:\n%s\n' "$ONLY"; exit 1; fi
mkdir -p tmp; COPY="$(mktemp -d -p "$PWD/tmp")"; trap 'rm -rf "$COPY"' EXIT
git ls-files -z -co --exclude-standard | while IFS= read -r -d '' f; do if [ -e "$f" ]; then printf '%s\0' "$f"; fi; done | tar --null -T - -cf - | tar -x -C "$COPY"
# In a commit from a second working folder Git names the real repository in GIT_DIR: without this line, init and add change that one.
while IFS= read -r name; do unset "$name"; done < <(git rev-parse --local-env-vars)
git -C "$COPY" init -q; git -C "$COPY" -c core.safecrlf=false add -Af
python3 -B tools/structure/check_structure.py --root "$COPY" --stages overview,requirements,design,implementation --exclude legacy
