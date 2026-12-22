"""Writes the attribution file (NOTICE.txt) of a release from the licence texts inside the built app.

Usage: python3 config/scripts/make_notice.py APP.apk NOTICE.txt
Parts, all read from the app itself, so the notice matches what ships:
  1. Flutter's own notice (assets/flutter_assets/NOTICES.Z): the Flutter engine, Dart and every app package
  2. CPython's licence (assets/stdlib.zip LICENSE.txt), which also names the libraries built into Python
  3. the licence files of each Python package (assets/sitepackages.zip, *.dist-info)
A part that is missing fails, so a release never goes out without its notice.
"""

import gzip
import io
import re
import sys
import zipfile


def licence_files(inner):
    """Licence texts of each Python package, by its dist-info folder."""
    found = {}
    for name in sorted(inner.namelist()):
        m = re.match(r"([^/]+)\.dist-info/(?:licenses/)?(.+)$", name)
        if m and re.search(r"(?i)licen[cs]e|copying|notice|authors", m.group(2)) and not name.endswith("/"):
            found.setdefault(m.group(1), []).append(name)
    return found


def main(apk, out):
    with zipfile.ZipFile(apk) as app:
        flutter = gzip.decompress(app.read("assets/flutter_assets/NOTICES.Z")).decode("utf-8")
        stdlib = zipfile.ZipFile(io.BytesIO(app.read("assets/stdlib.zip")))
        python = stdlib.read("LICENSE.txt").decode("utf-8", "replace")
        site = zipfile.ZipFile(io.BytesIO(app.read("assets/sitepackages.zip")))
        packages = licence_files(site)
        dists = {
            n.split("/")[0][: -len(".dist-info")] for n in site.namelist() if n.split("/")[0].endswith(".dist-info")
        }
        licensed = {
            d
            for d, names in packages.items()
            if any(re.search(r"(?i)licen[cs]e|copying|notice", n.split("/")[-1]) for n in names)
        }
        if dists - licensed:
            sys.exit(f"no licence file inside the app for: {', '.join(sorted(dists - licensed))}")
        parts = [
            "DK Bond Tracker: notices of the open source parts inside this app.",
            "Each part keeps its own licence; the texts below are copied from the app file itself.",
            "",
            "=" * 78,
            "1. Flutter, Dart and the app packages",
            "=" * 78,
            flutter,
            "",
            "=" * 78,
            "2. Python (CPython) and the libraries built into it",
            "=" * 78,
            python,
            "",
            "=" * 78,
            "3. Python packages",
            "=" * 78,
        ]
        for dist in sorted(packages):
            for name in packages[dist]:
                parts += [
                    "",
                    "-" * 78,
                    f"{dist}: {name.split('/', 1)[1]}",
                    "-" * 78,
                    site.read(name).decode("utf-8", "replace"),
                ]
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(parts) + "\n")
    print(f"{out}: Flutter notice, CPython licence and {len(packages)} Python packages")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: make_notice.py APP.apk NOTICE.txt")
    main(sys.argv[1], sys.argv[2])
