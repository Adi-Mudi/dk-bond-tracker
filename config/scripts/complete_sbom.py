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
    epoch = int(os.environ.get("SOURCE_DATE_EPOCH", "0")) or int(datetime.datetime.now(datetime.UTC).timestamp())
    meta = bom.setdefault("metadata", {})
    meta["timestamp"] = datetime.datetime.fromtimestamp(epoch, datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    meta["authors"] = [{"name": PROJECT["name"]}]
    meta["supplier"] = PROJECT
    root = meta["component"]
    root["supplier"] = PROJECT
    root.setdefault("bom-ref", "dk-bond-tracker")
    py, pub, mvn, problems = python_hashes(), pub_hashes(), maven_hashes(), []
    parts = [c for c in bom["components"] if c.get("purl")]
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
            continue
        if sums:
            c["hashes"] = [{"alg": "SHA-256", "content": h} for h in sums]
        elif kind in ("pypi", "pub", "maven"):
            problems.append(f"{c['purl']}: no checksum in the lock file")
        if not c.get("version"):
            problems.append(f"{c['name']}: no version")
    bom["components"] = parts
    bom["dependencies"] = [{"ref": root["bom-ref"], "dependsOn": [c["bom-ref"] for c in parts]}]
    bom["compositions"] = [
        {
            "aggregate": "incomplete",
            "assemblies": [root["bom-ref"]],
            "note": "the app holds every part; which part needs which is not in the lock files",
        }
    ]
    Path(path).write_text(json.dumps(bom, indent=1, ensure_ascii=False) + "\n")
    with_sums = sum(1 for c in parts if c.get("hashes"))
    print(f"{path}: {len(parts)} parts, {with_sums} with checksums (the Flutter SDK parts are pinned by its commit)")
    if problems:
        sys.exit("\n".join(problems))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: complete_sbom.py PARTS.cdx.json")
    main(sys.argv[1])
