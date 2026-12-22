"""Completes the parts list (CycloneDX) of a release with the NTIA minimum elements that Syft leaves out.

Usage: python3 config/scripts/complete_sbom.py PARTS.cdx.json
  author and supplier of the list; one fixed timestamp (SOURCE_DATE_EPOCH, the commit time)
  each part: its supplier (the registry, and the group for Maven) and its SHA-256 checksums from the lock files
             (Maven: apps/frontend/android/gradle/verification-metadata.xml)
  relations: the app depends on every part; which part needs which is not known from the lock files, so the
             list says so (composition "incomplete")
Lock-file entries without a package address (purl) are dropped: they are the source files, not parts.
Fails when a part has no version, or a Python, pub.dev or Maven package has no checksum (parts of the Flutter SDK are
pinned by the SDK commit instead).
"""

import datetime
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FLUTTER_VERSION = (ROOT / "apps/frontend/.flutter-version").read_text().strip()
FLUTTER_COMMIT = re.search(
    r"FLUTTER_COMMIT: ([0-9a-f]{40})", (ROOT / ".github/workflows/app-release.yml").read_text()
).group(1)
PROJECT = {"name": "DK Bond Tracker project", "url": ["https://github.com/Adi-Mudi/dk-bond-tracker"]}


def python_hashes():
    found, name = {}, None
    for line in (ROOT / "apps/backend/requirements-android.lock").read_text().splitlines():
        m = re.match(r"([A-Za-z0-9_.-]+)==(\S+)", line)
        if m:
            name = (re.sub(r"[-_.]+", "-", m.group(1)).lower(), m.group(2))
            found[name] = []
        for h in re.findall(r"--hash=sha256:([0-9a-f]{64})", line):
            found[name].append(h)
    return found


def pub_hashes():
    """(name, version) -> sha256 of each hosted package; packages of the Flutter SDK -> None (pinned by its commit)."""
    lock, found = (ROOT / "apps/frontend/pubspec.lock").read_text(), {}
    for name, body in re.findall(r"(?ms)^  (\w+):\n(.*?)(?=^  \w+:|^sdks:)", lock):
        version = re.search(r'version: "([^"]+)"', body).group(1)
        sha = re.search(r'sha256: "?([0-9a-f]{64})', body)
        found[(name, version)] = sha.group(1) if sha else None
    return found


def maven_hashes():
    """(group, name, version) -> sha256 of the jar or aar, from Gradle's verification file."""
    ns = {"v": "https://schema.gradle.org/dependency-verification"}
    tree = ET.parse(ROOT / "apps/frontend/android/gradle/verification-metadata.xml")  # noqa: S314 - our own committed file
    found = {}
    for c in tree.getroot().iterfind(".//v:component", ns):
        arts = {
            a.get("name"): a.find("v:sha256", ns).get("value")
            for a in c.iterfind("v:artifact", ns)
            if a.find("v:sha256", ns) is not None
        }
        sums = [h for n, h in arts.items() if n.endswith((".jar", ".aar"))]
        sums = (
            sums
            or [h for n, h in arts.items() if n.endswith(".module")]
            or [h for n, h in arts.items() if n.endswith(".pom")]
        )  # umbrella or version list
        found[(c.get("group"), c.get("name"), c.get("version"))] = sums
    return found


def native_parts():
    """CPython and its Dart bridge for the two shipped phone types, with the checksums of python-android.sha256."""
    parts = []
    for sha, rel in re.findall(
        r"(?m)^([0-9a-f]{64})  (\S+)$", (ROOT / "apps/backend/python-android.sha256").read_text()
    ):
        if "armeabi-v7a" in rel:
            continue  # not shipped (split per phone type: arm64-v8a and x86_64)
        kind, version, file = rel.split("/")
        name = {"python-build": "cpython-android", "dart-bridge": "dart-bridge"}[kind]
        abi = re.search(r"(arm64-v8a|x86_64)", file).group(1)
        parts.append(
            {
                "bom-ref": f"{name}-{abi}",
                "type": "library",
                "name": name,
                "version": version.lstrip("v"),
                "purl": f"pkg:generic/{name}@{version.lstrip('v')}?arch={abi}&download_url=https://github.com/flet-dev/{kind}/releases/download/{version}/{file}",
                "hashes": [{"alg": "SHA-256", "content": sha}],
                "supplier": {"name": "flet-dev (GitHub releases)", "url": [f"https://github.com/flet-dev/{kind}"]},
            }
        )
    return parts


def supplier(purl):
    kind = purl.split(":", 1)[1].split("/", 1)[0]
    if kind == "maven":
        group = purl.split("/")[1]
        return {"name": f"{group} (Maven repository)"}
    return {
        "pypi": {"name": "Python Package Index (PyPI)", "url": ["https://pypi.org"]},
        "pub": {"name": "pub.dev", "url": ["https://pub.dev"]},
    }.get(kind, {"name": kind})


def main(path):
    bom = json.loads(Path(path).read_text())
    if not os.environ.get("SOURCE_DATE_EPOCH", "").isdigit():
        sys.exit("SOURCE_DATE_EPOCH is needed: the commit time, so the list does not depend on the clock")
    epoch = int(os.environ["SOURCE_DATE_EPOCH"])
    meta = bom.setdefault("metadata", {})
    meta["timestamp"] = datetime.datetime.fromtimestamp(epoch, datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    meta["authors"] = [{"name": PROJECT["name"]}]
    meta["supplier"] = PROJECT
    root = meta["component"]
    root["supplier"] = PROJECT
    root.setdefault("bom-ref", "dk-bond-tracker")
    py, pub, mvn, problems = python_hashes(), pub_hashes(), maven_hashes(), []
    parts = [c for c in bom["components"] if c.get("purl")]
    problems += [
        f"{c.get('name')}: a part without a package address (purl)"
        for c in bom["components"]
        if not c.get("purl") and c.get("type") != "file"
    ]
    for c in parts:
        c["supplier"] = supplier(c["purl"])
        kind = c["purl"].split(":", 1)[1].split("/", 1)[0]
        sums = {
            "pypi": py.get((re.sub(r"[-_.]+", "-", c["name"]).lower(), c.get("version")), []),
            "pub": [pub[(c["name"], c.get("version"))]] if pub.get((c["name"], c.get("version"))) else [],
            "maven": mvn.get((c.get("group") or c["purl"].split("/")[1], c["name"], c.get("version")), []),
        }.get(kind, [])
        if kind == "pub" and c["name"] in {n for (n, _v), h in pub.items() if h is None}:
            c["supplier"] = {
                "name": "Flutter SDK (pinned by its commit)",
                "url": ["https://github.com/flutter/flutter"],
            }
            c["version"] = FLUTTER_VERSION  # the SDK's own version, not the placeholder of the lock file
            c["purl"] = f"pkg:pub/{c['name']}@{FLUTTER_VERSION}"
            c["properties"] = [p for p in c.get("properties", []) if not p["name"].startswith("syft:cpe23")]
            c["properties"].append({"name": "flutter:commit", "value": FLUTTER_COMMIT})
            continue
        if sums:
            c["hashes"] = [{"alg": "SHA-256", "content": h} for h in sums]
        elif kind in ("pypi", "pub", "maven"):
            problems.append(f"{c['purl']}: no checksum in the lock file")
        if not c.get("version"):
            problems.append(f"{c['name']}: no version")
    bom["components"] = parts = parts + native_parts()
    bom["dependencies"] = [{"ref": root["bom-ref"], "dependsOn": [c["bom-ref"] for c in parts]}]
    bom["compositions"] = [
        {
            "aggregate": "incomplete",
            "assemblies": [root["bom-ref"]],
            "note": "the app holds every part; which part needs which is not in the lock files",
        }
    ]
    if problems:  # the file stays as it was
        sys.exit("\n".join(problems))
    Path(path).write_text(json.dumps(bom, indent=1, ensure_ascii=False) + "\n")
    with_sums = sum(1 for c in parts if c.get("hashes"))
    print(f"{path}: {len(parts)} parts, {with_sums} with checksums (the Flutter SDK parts are pinned by its commit)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: complete_sbom.py PARTS.cdx.json")
    main(sys.argv[1])
