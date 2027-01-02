#!/usr/bin/env bash
# Tries scroll-look.sh against the invented phone, every way at the same time, about 1 minute: try.sh <new folder> <python with the engine's libraries>
# A way is good when the finished app is on the phone at the end, and numbers stand only in a whole run.
set -euo pipefail
mkdir "$1"; W="$(cd "$1" && pwd)"; PY="$2"; H="$(cd "$(dirname "$0")" && pwd)"; mkdir "$W/given"
"$PY" -B "$H/../../../apps/backend/tests/phone_data.py" "$W/given" > /dev/null
for k in app twin old new; do mkdir -p "$W/files/$k"; echo "$k" > "$W/files/$k/app-signed.apk"; done
way() {   # way <fault> <at which start> <code> <what stands on the phone> <words that must be said>
  local P="$W/phone-$1" said code=0; mkdir "$P"; cp "$W/files/app/app-signed.apk" "$P/installed.apk"; cp "$W/given/bonds-400.db" "$P/bonds.db"
  INVENTED="$P" FAULT="$1" FAULT_AT="$2" ONE_FILES="$W/files" TMPDIR="$W" PATH="$H:$PATH" timeout -k 5 300 \
    bash "$H/../scroll-look.sh" invented "$W/given/bonds-100.db" "$W/run-$1" > "$W/$1.txt" 2>&1 || code=$?
  said="$(cat "$W/$1.txt")"
  if [ "$code" = "$3" ] && [ "$(cat "$P/installed.apk")" = "$4" ] && [[ "$said" == *"$5"* ]] && { [[ "$said" == *"the run is whole"* ]] || [[ "$said" != *"THE START"* ]]; }
  then echo "good: $1"; else echo "WRONG: $1, code $code, see $W/$1.txt"; return 1; fi; }
ways=()
while read -r fault at code app words; do way "$fault" "$at" "$code" "$app" "$words" & ways+=($!); done <<'T'
none 0 0 app graphics chip: speed now, MHz: bad
install 0 1 app the measuring file could not be installed
lock 6 1 app the phone is locked during
real 9 1 app the real app is open during
crash 7 1 app the app closed at once
cable 4 1 old NOT the finished app is on the phone. Plug the cable in
cable-back 9 1 app PROVED: the 400 rows
bonds 0 1 app CHANGED: 400 rows before, 399 now
secrets 0 1 app CHANGED: the file of the secrets
clock 0 1 app THE RUN IS NOT WHOLE
noread 0 0 app not readable on this phone: graphics chip
T
bad=0; for one in "${ways[@]}"; do wait "$one" || bad=1; done; exit "$bad"
