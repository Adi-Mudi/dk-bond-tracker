#!/usr/bin/env bash
# The versions of this branch against feat; part of `make check`.
# The version robot takes "-dev.N" away, which nobody else may do. So only its exact release is read as one: every commit
# is by the robot, and the program of feat (never the one of this branch) makes the same files. Else the normal check.
# Usage: check_branch_versions.sh BASE
set -euo pipefail
base=$1
python=${PYTHON:-python3}
robot='github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com>'   # release.yml signs with it
way=()
if [ "$(git log --no-merges --format='%an <%ae>' "$base..HEAD" | sort -u)" = "$robot" ]; then
  [ -z "${TMPDIR:-}" ] || mkdir -p "$TMPDIR"   # the Makefile names a folder that may not be there yet
  folder=$(mktemp -d)
  trap 'rm -r -- "${folder:?}"' EXIT
  git archive "$base" tools/versioning | tar -x -C "$folder"
  if "$python" -B "$folder/tools/versioning/release.py" --is-release "$base"; then way=(--promotion); fi
fi
"$python" -B tools/versioning/check_versions.py --base "$base" "${way[@]}"
