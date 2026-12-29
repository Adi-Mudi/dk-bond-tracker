#!/usr/bin/env bash
# Speed and memory of the engine with the full data set (test plan 9.1, 9.16).
#   speed_test.sh        every number must be within its limit
#   speed_test.sh fault  an engine that is slow at one address and keeps too much memory: the test must name both (7.4)
# Runs in a network of its own that has only this process, so no website can be reached. Needs .venv; about 2 minutes.
set -euo pipefail
cd "$(dirname "$0")/../.."
FAULT="${1:-}"
[[ "$FAULT" =~ ^(fault)?$ ]] || { echo "speed_test.sh [fault]" >&2; exit 2; }
if [ "${DKBT_CLOSED:-}" != yes ]; then
  AS=(unshare --net --map-root-user)
  "${AS[@]}" true 2> /dev/null || AS=(sudo -n unshare --net)
  exec "${AS[@]}" env DKBT_CLOSED=yes bash "$0" "$@"
fi
ip link set lo up
[ "$(tail -n +3 /proc/net/dev | cut -d: -f1 | tr -d ' \n')" = lo ] || { echo "the network has a way out" >&2; exit 1; }
command -v curl > /dev/null || { echo "curl is missing, so nobody can try to reach a website" >&2; exit 1; }
if curl -s -m 5 -o /dev/null https://nsdl.com; then echo "a website can be reached" >&2; exit 1; fi
OUT="$PWD/tmp/speed${FAULT:+-$FAULT}"
rm -rf "$OUT" && mkdir -p "$OUT"
.venv/bin/python -B apps/backend/tests/speed_engine.py "$OUT" ${FAULT:+"$FAULT"}
