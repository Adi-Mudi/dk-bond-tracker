#!/usr/bin/env bash
# Import rules of the app (Essentials 0.5, 0.6, 0.12, 0.17; folders: tools/structure/structure.json),
# no raw colour or text size outside core/theme/ (Essential 3), no database file name in the app (SEC-01, FEAT-236 XC-1),
# and nothing that trusts a wrong certificate, also in the Android part beside the lib folder.
# Usage: config/scripts/check_flutter_imports.sh [lib folder]
set -euo pipefail
python3 -B - "${1:-$(dirname "$0")/../../apps/frontend/lib}" <<'PY'
import re
import sys
from pathlib import Path

LIB = Path(sys.argv[1])
NETWORK = ("dart:io", "package:http/", "package:flutter_secure_storage/", "package:serious_python/", "package:path_provider/", "package:local_auth/")
HELPERS = {"utils", "constants", "theme"}   # pure code in core/
files = sorted(f for f in LIB.rglob("*.dart") if not f.relative_to(LIB).as_posix().startswith("l10n/app_localizations"))   # written by flutter gen-l10n
if not files:
    sys.exit(f"no Dart files in {LIB}: nothing was checked")
bad = []


def place(parts):
    """feature and layer of a path below lib/, for example ('goals', 'data')"""
    return (parts[1], parts[2] if len(parts) > 3 else "") if parts[0] == "features" and len(parts) > 2 else (None, parts[0])


for f in files:
    parts = f.relative_to(LIB).parts
    feature, layer = place(parts)
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group().count("\n"), f.read_text(encoding="utf-8"), flags=re.S)
    if parts[:2] != ("core", "theme"):
        for m in re.finditer(r"\b(?:(?:Material(?:Accent)?)?Color\(|ColorSwatch\b|Color\.(?:from\w*|new|lerp)\b|(?:Cupertino)?Colors\.(?!transparent\b(?!\.with))|fontSize:|fontFamily:)", text):
            bad.append(f"{f}:{text.count(chr(10), 0, m.start()) + 1} use the values of core/theme/app_theme.dart: {m.group()}")
    for m in re.finditer(r"\b(?:legacy-)?bonds(?:\.new)?\.db\b", text):   # SEC-01: only the engine opens the database files
        bad.append(f"{f}:{text.count(chr(10), 0, m.start()) + 1} only the engine opens a database file (SEC-01): {m.group()}")
    trust = "badCertificateCallback|onBadCertificate|HttpOverrides|setTrustedCertificates(?!Bytes)\\w*|allowLegacyUnsafeRenegotiation"
    if parts != ("core", "network", "web_client.dart"):   # only the line to the engine trusts one certificate of its own (ADR-0068)
        trust += r"|setTrustedCertificatesBytes|withTrustedRoots:\s*false"
    for m in re.finditer(rf"\b(?:{trust})", text):
        bad.append(f"{f}:{text.count(chr(10), 0, m.start()) + 1} certificates are always checked: {m.group()}")
    may_store = layer == "data" if feature else parts[0] == "main.dart" or parts[:2] in {("core", "network"), ("core", "storage")}
    if not may_store:
        for m in re.finditer(r"\b\w*(?:MethodChannel|EventChannel|MessageChannel)\b", text):
            bad.append(f"{f}:{text.count(chr(10), 0, m.start()) + 1} only data/, core/network/, core/storage/ and main.dart call the phone directly: {m.group()}")
    for m in re.finditer(r"""^\s*(?:import|export|part)\s+(?!of\b)([^;]+);""", text, re.M):
        n = text.count("\n", 0, m.start(1)) + 1
        for target in re.findall(r"""['"]([^'"]+)['"]""", m.group(1)):   # also conditional imports
            def no(rule):
                bad.append(f"{f}:{n} {rule}: {target}")
            if target.startswith("package:app/"):
                to = tuple(target[len("package:app/"):].split("/"))
                to_feature, to_layer = place(to)
                if feature and layer in ("presentation", "domain") and to[:2] in {("core", "network"), ("core", "storage")}:
                    no("a page or a rule does not call the engine directly, it uses a repository in data/")
                elif to[0] == "main.dart":
                    no("nothing imports main.dart")
                elif not feature and layer == "core" and parts[1] in HELPERS and to[:2] in {("core", "network"), ("core", "storage")}:
                    no("a helper has no network, file or storage access")
                elif to_feature and layer == "core" and not feature:
                    no("core/ imports no feature")
                elif to_feature and feature and to_feature != feature:
                    no("a feature imports no other feature")
                elif to_feature and feature and (layer, to_layer) in {("data", "presentation"), ("domain", "presentation"), ("domain", "data")}:
                    no(f"{layer}/ does not import {to_layer}/")
                elif to_feature and feature and layer == "presentation" and to[3:4] == ("services",):
                    no("a page does not call a service directly, it uses a repository")
            elif ":" not in target:
                if not m.group().lstrip().startswith("part"):
                    no("use package:app/, not a relative path")
            elif feature and layer == "domain" and target.startswith("package:flutter/"):
                no("domain/ has no Flutter import")
            elif target.startswith(NETWORK) and not may_store:
                no("only data/, core/network/, core/storage/ and main.dart have network, file or storage access")
            elif not feature and parts[1:2] and parts[1] in HELPERS and target == "package:flutter/services.dart":
                no("a helper does not call the phone")
android = LIB.parent / "android/app/src/main"
TRUST_ALL = r"X509TrustManager|HostnameVerifier|ALLOW_ALL_HOSTNAME|onReceivedSslError|<certificates\b[^>]*src=\"user\"|usesCleartextTraffic=\"true\"|<base-config[^>]*cleartextTrafficPermitted=\"true\""
for f in sorted(p for p in android.rglob("*") if p.suffix in {".kt", ".java", ".xml"}):
    text = f.read_text(encoding="utf-8")
    for m in re.finditer(TRUST_ALL, text):
        bad.append(f"{f}:{text.count(chr(10), 0, m.start()) + 1} certificates are always checked: {m.group()}")
if bad:
    print(f"app import rules: {len(bad)} broken", *bad, sep="\n  ")
    sys.exit(1)
print(f"app import rules: {len(files)} files, 0 broken")
PY
