"""A copy of the source of the framework and of every library in the app, at our fixed versions (kit point 11.8).

If a maker deletes a project, we can still read, build and repair what is in the app. The list stands in docs/stack/source-list.json:
  files     packages: the address of the source archive and its SHA-256. pub.dev and PyPI tell it, for Android packages it is computed
  projects  Flutter, Dart, Skia, Python, SQLite and the bridge between them: the commit and, once the copy exists, its SHA-256
  inside    packages whose source stands in one of the projects, with the reason
Nothing is copied yet: where the files lie in this repository needs the Developer's yes. Until `copies` in the list says
"approved", --store refuses, and the check only says that the copies are missing.

Usage: copy_sources.py              offline: the list fits the lock files (make check)
       copy_sources.py --write      reads addresses and checksums of new versions; needs gh
       copy_sources.py --store      copies what is missing into the release of the list and compares what is there (needs gh)
"""

import hashlib
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_origin as origin

LIST = "docs/stack/source-list.json"
APP = "apps/frontend/pubspec.lock"
ENGINE = ("requirements.lock", "requirements-android.lock")
PYTHON_FILES = "apps/backend/python-android.sha256"
REGISTER = "docs/stack/stack-register.json"
SHA = re.compile(r"[0-9a-f]{64}")
PROJECTS = {
    "flutter": ("flutter/flutter", "{flutter}"),
    "dart-sdk": ("dart-lang/sdk", "{dart}"),
    "skia": ("google/skia", "{skia}"),
    "cpython": ("python/cpython", "v{python}"),
    "dart-bridge": ("flet-dev/dart-bridge", "v{bridge}"),
    "python-build": ("flet-dev/python-build", "{build}"),
    "sqlite": ("sqlite/sqlite", "version-{sqlite}"),
}


def packages(read=origin.text):
    """(registry, name) -> version of everything that is in the app or builds it."""
    blocks = re.findall(
        r'(?ms)^  (\w+):\n    dependency:(?:(?!^  \w).)*?source: hosted\n    version: "([^"]+)"', read(APP)
    )
    found = {("pub", name): version for name, version in blocks}
    for lock in ENGINE:
        found |= {("pypi", n): v for n, v in re.findall(r"(?m)^([\w.-]+)==([^\s;\\]+)", read(f"apps/backend/{lock}"))}
    return found | {("maven", n): v for n, v in re.findall(r"(?m)^([^:#\s]+:[^:]+):([^=]+)=", read(origin.ANDROID))}


def fixed(read=origin.text):
    """The versions of the projects that our own files fix; Dart and Skia are fixed by the Flutter version."""
    files, parts = read(PYTHON_FILES), json.loads(read(REGISTER))["components"]
    return {
        "flutter": read("apps/frontend/.flutter-version").strip(),
        "python": re.search(r"python-build/v([\d.]+)/", files)[1],
        "bridge": re.search(r"dart-bridge/v([\d.]+)/", files)[1],
        "sqlite": next(c["version"] for c in parts if c["name"] == "SQLite"),
    }


def file_name(row):
    ending = row["url"].rpartition("/")[2]
    return f"{row['registry']}--{row['name'].replace(':', '--')}-{row['version']}--{ending}"


def project_name(name, row):
    return f"project--{name}-{row['commit']}.tar.gz"


def gaps(book, wanted, versions):
    """What is missing, too much or without a fingerprint."""
    rows = {(r["registry"], r["name"]): r for r in book["files"]}
    inside = {tuple(key.split(" ", 1)): why for key, why in book["inside"].items()}
    out = [
        f"{name} {version} ({kind}) is not in {LIST}"
        for (kind, name), version in sorted(wanted.items())
        if (kind, name) not in inside and rows.get((kind, name), {}).get("version") != version
    ]
    out += [
        f"{name} ({kind}) is in {LIST}, but in no lock file"
        for kind, name in sorted((rows.keys() | inside.keys()) - wanted.keys())
    ]
    out += [
        f"{name}: stands twice"
        for (_, name), n in Counter([*((r["registry"], r["name"]) for r in book["files"]), *inside]).items()
        if n > 1
    ]
    out += [
        f"{r['name']}: no SHA-256 or no https address"
        for r in book["files"]
        if not SHA.fullmatch(r["sha256"]) or not r["url"].startswith("https://")
    ]
    out += [
        f"{key}: no reason why its source is not copied by itself"
        for key, why in book["inside"].items()
        if len(why) < 10
    ]
    out += [f"project {name} is not in {LIST}" for name in PROJECTS.keys() - book["projects"].keys()]
    for name, row in book["projects"].items():
        if not re.fullmatch(r"[0-9a-f]{40}", row["commit"]) or (
            book["copies"] == "approved" and not SHA.fullmatch(row["sha256"] or "")
        ):
            out.append(f"project {name}: no commit, or no SHA-256 of the copy; run --store, then --write")
    out += [
        f"project versions: {LIST} says {book['versions'].get(k)} for {k}, our files say {v}"
        for k, v in versions.items()
        if book["versions"].get(k) != v
    ]
    return out


def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout


def stored(store):
    """file name -> SHA-256 of what lies in the store, as GitHub computes it."""
    names = gh(
        "api", "--paginate", f"repos/{store}/releases?per_page=100", "--jq", '.[].assets[] | "\\(.name) \\(.digest)"'
    )
    return {name: told.removeprefix("sha256:") for name, told in (line.split() for line in names.splitlines())}


def source_of(kind, name, version):
    """The row of one package, or the reason why it has none."""
    if kind == "pub":
        told = json.loads(origin.get(f"https://pub.dev/api/packages/{name}/versions/{version}"))
        return {"url": told["archive_url"], "sha256": told["archive_sha256"]}
    if kind == "pypi":
        told = json.loads(origin.get(f"https://pypi.org/pypi/{name}/{version}/json"))["urls"]
        file = next((f for f in told if f["packagetype"] == "sdist"), None)
        return file and {"url": file["url"], "sha256": file["digests"]["sha256"]}
    group, _, part = name.partition(":")
    for host in origin.HOSTS:
        url = f"{host}/{group.replace('.', '/')}/{part}/{version}/{part}-{version}-sources.jar"
        if body := origin.get(url):
            return {"url": url, "sha256": hashlib.sha256(body).hexdigest()}
    return None


def write():
    book = json.loads(origin.text(LIST))
    wanted, old = packages(), {(r["registry"], r["name"], r["version"]): r for r in book["files"]}
    new = [key for key, version in wanted.items() if (*key, version) not in old and " ".join(key) not in book["inside"]]
    with ThreadPoolExecutor(6) as pool:
        found = dict(zip(new, pool.map(lambda key: source_of(*key, wanted[key]), new), strict=True))
    for (kind, name), row in found.items():
        if row:
            old[kind, name, wanted[kind, name]] = {"registry": kind, "name": name, "version": wanted[kind, name], **row}
        else:
            print(f"no source archive: {kind} {name} {wanted[kind, name]}; say in `inside` where its source stands")
    book["files"] = [row for key, row in sorted(old.items()) if wanted.get(key[:2]) == key[2]]
    versions = fixed()
    told = origin.get(f"https://raw.githubusercontent.com/flutter/flutter/{versions['flutter']}/DEPS").decode()
    ours = re.search(r"([0-9a-f]{64})  python-build/", origin.text(PYTHON_FILES))[1]
    query = f'.[]|select(any(.assets[]; .digest == "sha256:{ours}")).tag_name'
    build = gh("api", "--paginate", f"repos/{PROJECTS['python-build'][0]}/releases?per_page=100", "--jq", query)
    named = (
        versions
        | {k: re.search(rf"'{k}_revision': '(\w+)'", told)[1] for k in ("dart", "skia")}
        | {"build": build.split()[0]}
    )
    have = stored(book["store"])
    for name, (repo, ref) in PROJECTS.items():
        commit = gh("api", f"repos/{repo}/commits/{ref.format(**named)}", "--jq", ".sha").strip()
        row = {"repo": repo, "ref": ref.format(**named), "commit": commit}
        book["projects"][name] = row | {"sha256": have.get(project_name(name, row))}
    book["versions"] = versions
    (origin.ROOT / LIST).write_text(json.dumps(book, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def fetch(url, place):
    subprocess.run(["curl", "-sSfL", "--retry", "3", "--proto", "=https", "-o", str(place), url], check=True)
    with place.open("rb") as body:
        return hashlib.file_digest(body, "sha256").hexdigest()


def commit_of(place):
    """Git writes the commit into the head of each archive that it makes."""
    with subprocess.Popen(["gzip", "-dc", str(place)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as unpack:
        return subprocess.run(
            ["git", "get-tar-commit-id"], stdin=unpack.stdout, capture_output=True, text=True, check=False
        ).stdout.strip()


def copy(book, have, put):
    """Copies what is missing; returns what is wrong. `put` lays one file into the store."""
    rows = [(file_name(r), r["url"], r["sha256"], None) for r in book["files"]]
    rows += [
        (project_name(n, r), f"https://codeload.github.com/{r['repo']}/tar.gz/{r['commit']}", r["sha256"], r["commit"])
        for n, r in book["projects"].items()
    ]
    out = [
        f"{name}: the copy in the store is another file"
        for name, _, sha, _ in rows
        if name in have and sha and have[name] != sha
    ]
    with tempfile.TemporaryDirectory() as folder:
        for name, url, sha, commit in rows:
            if name in have:
                continue
            place = Path(folder) / name
            got = fetch(url, place)
            if (sha and got != sha) or (commit and commit_of(place) != commit):
                out.append(f"{name}: {url} gives another file than our list says")
            else:
                put(place)
                print(f"copied {got} {name}")
            place.unlink()
    return out


def main(argv):
    if argv == ["--write"]:
        write()
    book = json.loads(origin.text(LIST))
    if argv == ["--store"] and book["copies"] != "approved":
        out = [f"nothing is copied: {book['copies']}"]
    elif argv == ["--store"]:
        year = f"sources-{book['release']}"
        out = copy(
            book,
            stored(book["store"]),
            lambda place: gh("release", "upload", year, str(place), "--repo", book["store"]),
        )
    else:
        out = gaps(book, packages(), fixed())
    for line in out:
        print(f"ERROR {line}")
    waits = "" if book["copies"] == "approved" else f"; no copy exists yet, {book['copies']}"
    print(f"source list: {len(book['files'])} packages, {len(book['projects'])} projects, {len(out)} problem(s){waits}")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
