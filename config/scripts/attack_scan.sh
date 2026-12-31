#!/usr/bin/env bash
# The attack test of the engine (test plan 9.2): OWASP ZAP attacks the running engine with every built operation.
#   attack_scan.sh        the engine of the app must show no finding
#   attack_scan.sh fault  an engine with a planted SQL fault: the scan must find it (test plan 7.4)
# Engine and scanner share a network that has no way out, not even to this computer. Needs docker and .venv.
set -euo pipefail
cd "$(dirname "$0")/../.."
IMAGE=ghcr.io/zaproxy/zaproxy:2.17.1@sha256:d0fa70b1d435b883ed66ab97f8b50a5406dc75e9fbaeef80a8884293c8f9437c
FAULT="${1:-}"
[[ "$FAULT" =~ ^(fault)?$ ]] || { echo "attack_scan.sh [fault]" >&2; exit 2; }
RUN="attack-$$"
OUT="$PWD/tmp/attack${FAULT:+-$FAULT}"
rm -rf "$OUT" && mkdir -p "$OUT" && chmod 777 "$OUT"   # the scanner writes its report as another user
end() { docker rm -f "$RUN-net" "$RUN-engine" "$RUN-zap" > /dev/null 2>&1 || true; }
trap end EXIT
stop() { echo "attack scan: $*" >&2; exit 1; }
inside() { docker exec "$RUN-net" "$@"; }

docker run -d --name "$RUN-net" --network none -v "$OUT:$OUT:ro" --entrypoint sleep "$IMAGE" 1800 > /dev/null
[ "$(inside cat /proc/net/dev | tail -n +3 | cut -d: -f1 | tr -d ' \n')" = lo ] || stop "the network has a way out"
inside curl --version > /dev/null || stop "curl is missing, so nobody can try to reach a website"
if inside curl -s -m 5 -o /dev/null https://nsdl.com; then stop "a website can be reached"; fi
PYTHON="$(readlink -f .venv/bin/python)"
PACKAGES="$(.venv/bin/python -c 'import sysconfig; print(sysconfig.get_path("purelib"))')"
mkdir "$OUT/run"; bash config/scripts/make_identity.sh > "$OUT/run/identity"
sed -n "/BEGIN CERT/,/END CERT/p" "$OUT/run/identity" > "$OUT/engine.crt"   # what the app would trust; the engine deletes the other file
docker run -d --name "$RUN-engine" --network "container:$RUN-net" --user "$(id -u):$(id -g)" -v "$PWD:$PWD" -w "$PWD" \
  -v "${PYTHON%/bin/*}:${PYTHON%/bin/*}:ro" -e PYTHONPATH="$PACKAGES" --entrypoint "$PYTHON" "$IMAGE" \
  -B apps/backend/tests/attack_engine.py "$OUT" ${FAULT:+"$FAULT"} > /dev/null
for _ in $(seq 1 30); do sleep 1; inside curl -s -o /dev/null --cacert "$OUT/engine.crt" https://127.0.0.1:5000/health && break; done
[ -s "$OUT/nonce.txt" ] || { docker logs "$RUN-engine" >&2; stop "the engine did not start"; }

# An empty answer (204) has no content type and no page that a policy could protect: no finding at these four addresses.
# ZAP knows only addresses, no methods: so the removal has a bond of its own, and the other answers of /bonds/{bondId} count.
EMPTY='https://127.0.0.1:5000/(bonds/BONDTOREMOVE|watch/bonds/BONDTHATISTHERE/seen|watch/sort|alerts/ALERTTHATISTHERE)'
printf '%s\tOUTOFSCOPE\t%s\n' 100001 "$EMPTY" 10038 "$EMPTY" > "$OUT/rules.conf"
KEY="-config replacer.full_list(0)"
HEADER="$KEY.description=key $KEY.enabled=true $KEY.matchtype=REQ_HEADER $KEY.matchstr=X-DKBT-Nonce"
HEADER="$HEADER $KEY.regex=false $KEY.replacement=$(cat "$OUT/nonce.txt")"
code=0
timeout 900 docker run --name "$RUN-zap" --network "container:$RUN-net" -v "$OUT:/zap/wrk:rw" "$IMAGE" \
  zap-api-scan.py -t contract.json -f openapi -c rules.conf -J report.json -T 5 -z "-silent $HEADER" > "$OUT/scan.txt" 2>&1 || code=$?
grep -vE '^PASS' "$OUT/scan.txt" || true
.venv/bin/python -B apps/backend/tests/attack_engine.py reached "$OUT" || stop "an operation was never reached, the scan proves nothing"
if [ -n "$FAULT" ]; then
  grep -q '^\(WARN\|FAIL\)-NEW: SQL Injection' "$OUT/scan.txt" || stop "the planted SQL fault was NOT found"
  echo "attack scan: the planted SQL fault was found"
else
  [ "$code" = 0 ] || stop "there are findings, or the scan did not end (code $code): $OUT"
  echo "attack scan: no finding"
fi
