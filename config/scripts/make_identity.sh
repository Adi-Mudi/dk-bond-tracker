#!/usr/bin/env bash
# Makes a key and a certificate for one start of the engine on a computer, as EngineIdentity.kt does on the phone.
# Both are printed and nothing is kept. Usage: make_identity.sh [address, for example IP:127.0.0.1]
set -euo pipefail
exec openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -noenc -days 2 -keyout - -out - -config <(printf '%s\n' \
  '[req]' 'distinguished_name = name' 'x509_extensions = own' 'prompt = no' '[name]' 'CN = engine' \
  '[own]' "subjectAltName = ${1:-IP:127.0.0.1}" 'basicConstraints = critical, CA:FALSE' 'keyUsage = critical, digitalSignature')
