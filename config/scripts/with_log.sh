#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")/../.." || exit 1
name="$1"
shift
mkdir -p tmp/test-logs
file="tmp/test-logs/$(date +%Y%m%d-%H%M%S)-$name-$(git rev-parse --short HEAD).log"
{
  echo "commit $(git rev-parse HEAD), changed files: $(git status --porcelain | wc -l)"
  echo "started $(date --iso-8601=seconds)"
  "$@"
  code=$?
  echo "ended $(date --iso-8601=seconds), exit code $code"
  exit "$code"
} 2>&1 | tee "$file"
code=${PIPESTATUS[0]}
echo "full log: $file"
exit "$code"
