#!/usr/bin/env bash
# Import rules of the app (Essentials 0.5, 0.6, 0.12, 0.17; folders: tools/structure/structure.json).
# Usage: config/scripts/check_flutter_imports.sh [lib folder]
set -euo pipefail
python3 -B - "${1:-$(dirname "$0")/../../apps/frontend/lib}" <<'PY'
import re
import sys
from pathlib import Path

LIB = Path(sys.argv[1])
NETWORK = ("dart:io", "package:http/", "package:flutter_secure_storage/", "package:serious_python/")
files = sorted(LIB.rglob("*.dart"))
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
    for m in re.finditer(r"""^\s*(?:import|export|part)\s+(?!of\b)([^;]+);""", text, re.M):
        n = text.count("\n", 0, m.start(1)) + 1
        for target in re.findall(r"""['"]([^'"]+)['"]""", m.group(1)):   # also conditional imports
            def no(rule):
                bad.append(f"{f}:{n} {rule}: {target}")
            if target.startswith("package:app/"):
                to = tuple(target[len("package:app/"):].split("/"))
                to_feature, to_layer = place(to)
                if to[0] == "main.dart":
                    no("nothing imports main.dart")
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
            elif feature and layer in ("presentation", "domain") and target.startswith(NETWORK):
                no(f"{layer}/ has no network, file or storage access")
if bad:
    print(f"app import rules: {len(bad)} broken", *bad, sep="\n  ")
    sys.exit(1)
print(f"app import rules: {len(files)} files, 0 broken")
PY
