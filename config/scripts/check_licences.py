#!/usr/bin/env python3
"""Licences of the app's Flutter packages, read from the licence file inside each package.

OSV-Scanner has no licence data for Dart, so security.sh covers the engine and Android and this file covers the app.
Allowed: docs/stack/licences.json. A package without a licence file, or with a text not known here, is refused.
"""

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[2]
OWN = {"app"}  # this project itself
TEXTS = {  # the first five are never on our list, so they are refused also when an allowed text stands beside them
    "GPL family": r"GNU (?:LESSER |AFFERO |LIBRARY )?GENERAL PUBLIC LICENSE",
    "SSPL": r"Server Side Public License",
    "EUPL": r"European Union Public Licen[cs]e",
    "source-available": r"Business Source License|Functional Source License|Elastic License|Commons Clause|PolyForm",
    "limited use": r"non-?commercial|proprietary and confidential|evaluation (?:purposes|use) only",
    "Apache-2.0": r"Apache License,?\s+Version 2\.0",
    "MPL-2.0": r"Mozilla Public License,? (?:Version|v\.?) ?2\.0",
    "MIT": r"Permission is hereby granted, free of charge",
    "BSD-3-Clause": r"Redistribution and use[\s\S]*(?:Neither the names? of|used to endorse)",
    "BSD-2-Clause": r"Redistribution and use",
    "ISC": r"Permission to use, copy, modify, and(?:/or)? distribute this software for any\s+purpose with or without fee",
    "Zlib": r"Altered source versions must be plainly marked as such",
    "PSF-2.0": r"PYTHON SOFTWARE FOUNDATION LICENSE",
    "ZPL-2.1": r"Zope Public License \(ZPL\) Version 2\.1",
    "Unicode-3.0": r"UNICODE LICENSE V3",
    "OFL-1.1": r"SIL OPEN FONT LICENSE",
    "blessing (public domain)": r"May you do good and not evil",
}


def licences(text: str) -> set[str]:
    """Every known licence whose words stand in the text."""
    found = {name for name, words in TEXTS.items() if re.search(words, text, re.IGNORECASE)}
    return found - {"BSD-2-Clause"} if "BSD-3-Clause" in found else found


def licence_files(folder: Path) -> list[Path]:
    """All licence files of a package; a package of the Flutter SDK without its own uses those of the SDK."""
    places = [folder, folder.parents[1]] if folder.parent.name == "packages" else [folder]
    for place in places:
        files = [
            f
            for f in sorted(place.iterdir())
            if re.search(r"(?i)licen[cs]e|copying|copyright|notice|third.?party|gpl", f.name) and f.is_file()
        ]
        if files:
            return files
    return []


def problems(config: Path, allowed: set[str]) -> tuple[int, list[str]]:
    """How many packages were read, and what is wrong."""
    packages = json.loads(config.read_text(encoding="utf-8"))["packages"]
    bad = []
    for package in packages:
        name = package["name"]
        if name in OWN:
            continue
        folder = (config.parent / unquote(urlparse(package["rootUri"]).path)).resolve()
        found: set[str] = set()
        for file in licence_files(folder):  # every file counts: one forbidden licence beside an allowed one is refused
            found |= licences(file.read_text(encoding="utf-8", errors="ignore"))
        if not found:
            bad.append(f"{name}: no known licence")
        elif found - allowed:
            bad.append(f"{name}: {', '.join(sorted(found - allowed))} is not allowed")
    return len(packages), bad


def main() -> int:
    """Checks the packages that `flutter pub get` chose."""
    config = ROOT / "apps/frontend/.dart_tool/package_config.json"
    allowed = set(json.loads((ROOT / "docs/stack/licences.json").read_text(encoding="utf-8"))["allowed_in_the_app"])
    count, bad = problems(config, allowed)
    print("\n".join(bad))
    print(f"licences: {count} app packages, {len(bad)} problem(s)")
    return 1 if bad or count < 2 else 0


if __name__ == "__main__":
    sys.exit(main())
